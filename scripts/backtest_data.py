"""
策略績效回測站資料管線（WORK 04）
──────────────────────────────────
由 .github/workflows/update-data.yml 執行，抓一份常用標的的日 K（Yahoo Finance），供 backtest.html 在瀏覽器端回測。
瀏覽器不能直接抓 Yahoo（CORS 擋），所以價格由 Actions 預先存進 data/bt/。

檔案配置（為了讓 repo 不要每天長一大包）
  data/bt/index.json          標的清單、每檔起訖日、更新時間
  data/bt/h/<代號>.json        今年以前的歷史日 K（只有遇到分割等回溯調整時才會改寫）
  data/bt/r/<代號>.json        今年以來的日 K + 2010 年起的現金股利（每天改寫，檔案很小）
價格為 Yahoo 已還原分割、未還原股利的 OHLC；股利另外列出，由前端決定要不要「還原權息」。
未收盤的當日 K 棒會被丟掉，只保留已收盤的資料。
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

TPE = timezone(timedelta(hours=8))
NOW = datetime.now(TPE)
BT = Path(__file__).resolve().parent.parent / "data" / "bt"
UA = {"User-Agent": "Mozilla/5.0"}
START = int(datetime(2010, 1, 1, tzinfo=timezone.utc).timestamp())

# (代號, 中文名稱, 市場, 類別)
TICKERS = [
    ("^TWII", "台灣加權指數", "TW", "指數"),
    ("0050.TW", "元大台灣50", "TW", "ETF"),
    ("006208.TW", "富邦台50", "TW", "ETF"),
    ("0056.TW", "元大高股息", "TW", "ETF"),
    ("00878.TW", "國泰永續高股息", "TW", "ETF"),
    ("2330.TW", "台積電", "TW", "個股"),
    ("2317.TW", "鴻海", "TW", "個股"),
    ("2454.TW", "聯發科", "TW", "個股"),
    ("2308.TW", "台達電", "TW", "個股"),
    ("2382.TW", "廣達", "TW", "個股"),
    ("2881.TW", "富邦金", "TW", "個股"),
    ("2603.TW", "長榮", "TW", "個股"),
    ("SPY", "S&P 500 ETF", "US", "ETF"),
    ("QQQ", "Nasdaq 100 ETF", "US", "ETF"),
    ("TLT", "20 年以上美債 ETF", "US", "ETF"),
    ("GLD", "黃金 ETF", "US", "ETF"),
    ("AAPL", "Apple", "US", "個股"),
    ("MSFT", "Microsoft", "US", "個股"),
    ("NVDA", "NVIDIA", "US", "個股"),
    ("TSLA", "Tesla", "US", "個股"),
    ("BTC-USD", "比特幣", "CRYPTO", "加密貨幣"),
]


def say(msg):
    print(f"[BT] {msg}", flush=True)


def fname(sym):
    return sym.replace("^", "_").replace("=", "_")


def fetch(sym):
    last = None
    for host in ("query1", "query2"):
        for i in range(3):
            try:
                r = requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}", headers=UA, timeout=30,
                                 params={"period1": START, "period2": int(time.time()) + 86400, "interval": "1d",
                                         "events": "div,split", "includeAdjustedClose": "false"})
                if r.status_code == 429:
                    raise RuntimeError("429 rate limited")
                r.raise_for_status()
                return r.json()["chart"]["result"][0]
            except Exception as e:  # noqa: BLE001
                last = e
                time.sleep(2 * (i + 1))
    raise last


def sig(x):
    """價格保留 4 位有效數字以上（小數最多 4 位），縮小檔案。"""
    if x >= 1000:
        return round(x, 1)
    if x >= 10:
        return round(x, 2)
    return round(x, 4)


def parse(res):
    meta = res["meta"]
    tz = timezone(timedelta(seconds=meta.get("gmtoffset", 0)))
    q = res["indicators"]["quote"][0]
    ts = res.get("timestamp") or []
    end = (meta.get("currentTradingPeriod") or {}).get("regular", {}).get("end")
    bars = []
    for k, t in enumerate(ts):
        o, h, l, c, v = q["open"][k], q["high"][k], q["low"][k], q["close"][k], (q.get("volume") or [None] * len(ts))[k]
        if None in (o, h, l, c) or c <= 0:
            continue
        d = datetime.fromtimestamp(t, tz).strftime("%Y-%m-%d")
        if bars and bars[-1][0] == d:
            bars.pop()  # 同一天重複時保留最後一筆
        bars.append([d, sig(o), sig(max(h, o, c)), sig(min(l, o, c)), sig(c), int(v or 0)])
    # 交易中（尚未收盤）的最後一根丟掉；加密貨幣 24 小時交易，丟掉今天（UTC）這根
    if bars:
        if meta.get("instrumentType") == "CRYPTOCURRENCY":
            if bars[-1][0] >= datetime.now(timezone.utc).strftime("%Y-%m-%d"):
                bars.pop()
        elif end and time.time() < end and bars[-1][0] == datetime.fromtimestamp(end, tz).strftime("%Y-%m-%d"):
            bars.pop()
    divs = []
    for ev in ((res.get("events") or {}).get("dividends") or {}).values():
        d = datetime.fromtimestamp(ev["date"], tz).strftime("%Y-%m-%d")
        divs.append([d, round(float(ev["amount"]), 6)])
    divs.sort()
    return meta, bars, divs


def write_if_changed(p: Path, obj):
    txt = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    if p.exists() and p.read_text("utf-8") == txt:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(txt, "utf-8")
    return True


def main():
    force = os.environ.get("BT_FORCE") == "1" or "--force" in sys.argv
    min_h = float(os.environ.get("BT_MIN_HOURS", "8"))
    idx_p = BT / "index.json"
    old = {}
    if idx_p.exists():
        try:
            old = json.loads(idx_p.read_text("utf-8"))
            g = datetime.fromisoformat(old["generated_at"])
            if NOW - g < timedelta(hours=min_h) and not force:
                say(f"回測資料產生於 {g:%m-%d %H:%M}，未滿 {min_h:g} 小時，跳過")
                return
        except Exception:  # noqa: BLE001
            old = {}
    year0 = f"{NOW.year}-01-01"
    items, ok, changed_hist = [], 0, 0
    prev = {t["sym"]: t for t in old.get("tickers", [])}
    for sym, name, mkt, cat in TICKERS:
        time.sleep(1.5)  # Yahoo 對連續請求會 429
        try:
            meta, bars, divs = parse(fetch(sym))
            if len(bars) < 300:
                raise RuntimeError(f"資料太少（{len(bars)} 根）")
        except Exception as e:  # noqa: BLE001
            say(f"{sym} 失敗：{str(e)[:100]}")
            if sym in prev:  # 沿用舊檔
                items.append({**prev[sym], "stale": True})
            continue
        hist = [b for b in bars if b[0] < year0]
        recent = [b for b in bars if b[0] >= year0]
        f = fname(sym)
        if write_if_changed(BT / "h" / f"{f}.json", {"sym": sym, "bars": hist}):
            changed_hist += 1
        write_if_changed(BT / "r" / f"{f}.json", {"sym": sym, "bars": recent, "divs": divs})
        items.append({"sym": sym, "file": f, "name": name, "market": mkt, "cat": cat,
                      "currency": meta.get("currency"), "first": bars[0][0], "last": bars[-1][0], "n": len(bars)})
        ok += 1
        say(f"{sym} {len(bars)} 根（{bars[0][0]} ~ {bars[-1][0]}），股利 {len(divs)} 筆")
    if not ok:
        say("全部失敗，保留舊資料")
        return
    out = {"generated_at": datetime.now(TPE).isoformat(timespec="seconds"), "source": "Yahoo Finance 日 K（已還原分割）",
           "fields": ["date", "open", "high", "low", "close", "volume"], "tickers": items}
    BT.mkdir(parents=True, exist_ok=True)
    idx_p.write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    say(f"完成：{ok}/{len(TICKERS)} 檔成功，歷史檔改寫 {changed_hist} 檔")


if __name__ == "__main__":
    main()
