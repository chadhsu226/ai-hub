"""
總經儀表板資料管線（WORK 03）
──────────────────────────────
由 .github/workflows/update-data.yml 在主管線之後執行，輸出 data/macro.json（及 macro.js）。
總經資料一天頂多更新一次，所以 data/macro.json 未滿 MACRO_MIN_HOURS（預設 6）小時就直接跳過。

資料來源
  - 殖利率曲線：美國財政部 Daily Treasury Par Yield Curve（FRED 的 DGS 系列即取自此處）
  - 有 FRED_API_KEY 時：FRED API（DFF、DFEDTARU/L、CPIAUCSL、CPILFESL、PCEPILFE、UNRATE、
    T10Y2Y、T10Y3M、USREC），月資料回溯至 1990 年，可看到歷次倒掛與衰退
  - 沒有金鑰時的備援：紐約聯準會 EFFR API、美國勞工統計局 BLS API v1（CPI、核心 CPI、失業率，約 10 年）
    （fred.stlouisfed.org 的免金鑰 CSV 會擋自動化連線，GitHub 機房與本機都逾時，所以不用）
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

TPE = timezone(timedelta(hours=8))
NOW = datetime.now(TPE)
DATA = Path(__file__).resolve().parent.parent / "data"
OUT = DATA / "macro.json"
UA = {"User-Agent": "Mozilla/5.0"}
SOURCES: dict = {}


def say(msg: str):
    print(f"[MACRO] {msg}", flush=True)


def source(key, name, url, ok, note=""):
    SOURCES[key] = {"name": name, "url": url, "ok": ok, "note": note, "fetched_at": datetime.now(TPE).isoformat(timespec="seconds")}


def http(method, url, *, retries=3, timeout=25, **kw):
    last = None
    for i in range(retries):
        try:
            r = requests.request(method, url, headers={**UA, **kw.pop("headers", {})}, timeout=timeout, **kw)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise last


# ───────────────────────── 財政部殖利率曲線 ─────────────────────────
TENORS = [("1 Mo", "1M"), ("3 Mo", "3M"), ("6 Mo", "6M"), ("1 Yr", "1Y"), ("2 Yr", "2Y"), ("3 Yr", "3Y"),
          ("5 Yr", "5Y"), ("7 Yr", "7Y"), ("10 Yr", "10Y"), ("20 Yr", "20Y"), ("30 Yr", "30Y")]


def treasury_rows(years: int = 3):
    rows = []
    for y in range(NOW.year - years + 1, NOW.year + 1):
        url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
               f"{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
        try:
            txt = http("GET", url).text
        except Exception as e:  # noqa: BLE001
            if y == NOW.year:  # 年初可能還沒有資料，不算失敗
                say(f"財政部 {y} 年資料取得失敗：{e}")
            continue
        for r in csv.DictReader(io.StringIO(txt)):
            try:
                m, d, yy = r["Date"].split("/")
                iso = f"{yy}-{m}-{d}"
            except (KeyError, ValueError):
                continue
            vals = {}
            for col, lab in TENORS:
                v = (r.get(col) or "").strip()
                vals[lab] = float(v) if v not in ("", "N/A") else None
            rows.append((iso, vals))
    rows.sort(key=lambda t: t[0])
    return rows


def curve_at(rows, target_iso):
    """target 當天或之前最近的一筆。"""
    best = None
    for d, v in rows:
        if d <= target_iso:
            best = (d, v)
        else:
            break
    return best


# ───────────────────────── FRED（需金鑰） ─────────────────────────
def fred(sid, key, start, **extra):
    j = http("GET", "https://api.stlouisfed.org/fred/series/observations",
             params={"series_id": sid, "api_key": key, "file_type": "json", "observation_start": start, **extra}).json()
    return [[o["date"], round(float(o["value"]), 3)] for o in j["observations"] if o["value"] not in (".", "")]


# ───────────────────────── 備援：NY Fed、BLS ─────────────────────────
def nyfed_effr(start):
    j = http("GET", "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json",
             params={"startDate": start, "endDate": NOW.date().isoformat()}).json()
    rows = sorted(j.get("refRates", []), key=lambda r: r["effectiveDate"])
    series = [[r["effectiveDate"], float(r["percentRate"])] for r in rows]
    last = rows[-1] if rows else {}
    return series, last.get("targetRateFrom"), last.get("targetRateTo")


def bls(series_ids, start_year):
    j = http("POST", "https://api.bls.gov/publicAPI/v1/timeseries/data/",
             json={"seriesid": series_ids, "startyear": str(start_year), "endyear": str(NOW.year)},
             headers={"Content-Type": "application/json"}).json()
    if j.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError("; ".join(j.get("message", [])) or j.get("status"))
    out = {}
    for s in j["Results"]["series"]:
        pts = []
        for o in s["data"]:
            if not o["period"].startswith("M") or o["period"] == "M13" or o["value"] in ("-", ""):
                continue
            pts.append([f"{o['year']}-{o['period'][1:]}-01", float(o["value"])])
        out[s["seriesID"]] = sorted(pts)
    return out


def yoy(levels):
    m = {d: v for d, v in levels}
    out = []
    for d, v in levels:
        y, mo = int(d[:4]), d[5:7]
        prev = m.get(f"{y - 1}-{mo}-01")
        if prev:
            out.append([d, round((v / prev - 1) * 100, 2)])
    return out


# ───────────────────────── 訊號 ─────────────────────────
def last(series):
    return series[-1] if series else None


def sahm(unrate):
    """Sahm 規則：近 3 月失業率均值 − 前 12 個月內 3 月均值最低點；≥0.5 代表衰退訊號。"""
    if len(unrate) < 15:
        return None
    vals = [v for _, v in unrate]
    ma = [sum(vals[i - 2:i + 1]) / 3 for i in range(2, len(vals))]
    cur = ma[-1]
    low = min(ma[-13:-1])
    return round(cur - low, 2)


def spread_signal(series, label):
    """倒掛狀態：inverted / uninverted（12 個月內曾倒掛、現已轉正）/ normal。"""
    if not series:
        return None
    d, v = series[-1]
    cutoff = (date.fromisoformat(d) - timedelta(days=365)).isoformat()
    recent = [x for x in series if x[0] >= cutoff]
    was_inv = any(x[1] < 0 for x in recent)
    streak_start = None
    if v < 0:
        for dd, vv in reversed(series):
            if vv < 0:
                streak_start = dd
            else:
                break
    state = "inverted" if v < 0 else ("uninverted" if was_inv else "normal")
    return {"label": label, "value": round(v, 2), "date": d, "state": state,
            "inverted_since": streak_start, "min_12m": round(min(x[1] for x in recent), 2) if recent else None}


# ───────────────────────── 主程式 ─────────────────────────
def main():
    force = os.environ.get("MACRO_FORCE") == "1" or "--force" in sys.argv
    min_h = float(os.environ.get("MACRO_MIN_HOURS", "6"))
    if OUT.exists() and not force:
        try:
            g = datetime.fromisoformat(json.loads(OUT.read_text("utf-8"))["generated_at"])
            if NOW - g < timedelta(hours=min_h):
                say(f"macro.json 產生於 {g:%m-%d %H:%M}，未滿 {min_h:g} 小時，跳過")
                return
        except Exception:  # noqa: BLE001
            pass

    key = os.environ.get("FRED_API_KEY", "").strip()
    mode = "fred" if key else "official"
    say(f"模式：{mode}")
    series, latest = {}, {}

    # 1) 殖利率曲線（兩種模式都用財政部）
    rows = treasury_rows(5)
    if rows:
        source("treasury", "美國財政部 Daily Treasury Par Yield Curve Rates",
               "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve", True)
        for lab, k in (("3M", "dgs3mo"), ("2Y", "dgs2"), ("10Y", "dgs10"), ("30Y", "dgs30")):
            series[k] = [[d, v[lab]] for d, v in rows if v.get(lab) is not None]
        t2 = [[d, round(v["10Y"] - v["2Y"], 2)] for d, v in rows if v.get("10Y") is not None and v.get("2Y") is not None]
        t3 = [[d, round(v["10Y"] - v["3M"], 2)] for d, v in rows if v.get("10Y") is not None and v.get("3M") is not None]
        series["t10y2y"], series["t10y3m"] = t2, t3
        d0 = rows[-1][0]
        snaps = []
        for lab, days in (("最新", 0), ("1 個月前", 30), ("1 年前", 365)):
            hit = curve_at(rows, (date.fromisoformat(d0) - timedelta(days=days)).isoformat())
            if hit:
                snaps.append({"label": lab, "date": hit[0], "values": [hit[1].get(t) for _, t in TENORS]})
        curve = {"tenors": [t for _, t in TENORS], "snapshots": snaps}
    else:
        source("treasury", "美國財政部 Daily Treasury Par Yield Curve Rates", "https://home.treasury.gov/", False, "無法取得")
        curve = None

    start_daily = (NOW.date() - timedelta(days=365 * 5)).isoformat()
    target = None
    if mode == "fred":
        def F(k, sid, start, label, **extra):
            try:
                series[k] = fred(sid, key, start, **extra)
                source(f"fred:{sid}", f"FRED {sid}（{label}）", f"https://fred.stlouisfed.org/series/{sid}", True)
            except Exception as e:  # noqa: BLE001
                source(f"fred:{sid}", f"FRED {sid}（{label}）", f"https://fred.stlouisfed.org/series/{sid}", False, str(e)[:120].replace(key, "***"))
                say(f"FRED {sid} 失敗")
        F("fedfunds", "DFF", start_daily, "有效聯邦基金利率")
        F("_tu", "DFEDTARU", (NOW.date() - timedelta(days=60)).isoformat(), "目標區間上限")
        F("_tl", "DFEDTARL", (NOW.date() - timedelta(days=60)).isoformat(), "目標區間下限")
        F("cpi_yoy", "CPIAUCSL", "1990-01-01", "CPI 年增率", units="pc1")
        F("core_cpi_yoy", "CPILFESL", "1990-01-01", "核心 CPI 年增率", units="pc1")
        F("core_pce_yoy", "PCEPILFE", "1990-01-01", "核心 PCE 年增率", units="pc1")
        F("unrate", "UNRATE", "1990-01-01", "失業率")
        F("t10y2y_long", "T10Y2Y", "1990-01-01", "10Y−2Y 月均", frequency="m")
        F("t10y3m_long", "T10Y3M", "1990-01-01", "10Y−3M 月均", frequency="m")
        F("usrec", "USREC", "1990-01-01", "NBER 衰退期間")
        tu, tl = series.pop("_tu", []), series.pop("_tl", [])
        if tu and tl:
            target = [tl[-1][1], tu[-1][1]]
        # FRED 的日資料比財政部晚一天左右；若財政部失敗，用 FRED 日利差補
        if not series.get("t10y2y"):
            F("t10y2y", "T10Y2Y", start_daily, "10Y−2Y 日資料")
            F("t10y3m", "T10Y3M", start_daily, "10Y−3M 日資料")
        if not series.get("unrate"):
            mode = "official"  # FRED 整體失敗 → 改走備援
    if mode == "official":
        try:
            s, lo, hi = nyfed_effr(start_daily)
            series["fedfunds"] = s
            target = [lo, hi] if lo is not None else None
            source("nyfed:effr", "紐約聯準會 EFFR（有效聯邦基金利率）", "https://www.newyorkfed.org/markets/reference-rates/effr", True)
        except Exception as e:  # noqa: BLE001
            source("nyfed:effr", "紐約聯準會 EFFR", "https://www.newyorkfed.org/markets/reference-rates/effr", False, str(e)[:120])
        try:
            b = bls(["CUUR0000SA0", "CUUR0000SA0L1E", "LNS14000000"], NOW.year - 9)
            series["cpi_yoy"] = yoy(b.get("CUUR0000SA0", []))
            series["core_cpi_yoy"] = yoy(b.get("CUUR0000SA0L1E", []))
            series["unrate"] = b.get("LNS14000000", [])
            source("bls", "美國勞工統計局 BLS（CPI-U、核心 CPI、失業率）", "https://www.bls.gov/data/", True, "未經季調 CPI 計算年增率")
        except Exception as e:  # noqa: BLE001
            source("bls", "美國勞工統計局 BLS", "https://www.bls.gov/data/", False, str(e)[:120])

    if not series.get("t10y2y") and not series.get("unrate"):
        say("主要資料都失敗，保留舊的 macro.json")
        return

    for k in ("fedfunds", "cpi_yoy", "core_cpi_yoy", "core_pce_yoy", "unrate", "dgs3mo", "dgs2", "dgs10", "dgs30", "t10y2y", "t10y3m"):
        s = series.get(k) or []
        if s:
            latest[k] = {"value": s[-1][1], "date": s[-1][0], "prev": s[-2][1] if len(s) > 1 else None,
                         "y1": next((v for d, v in reversed(s) if d <= (date.fromisoformat(s[-1][0]) - timedelta(days=365)).isoformat()), None)}

    sh = sahm(series.get("unrate", []))
    cpi = latest.get("core_pce_yoy") or latest.get("core_cpi_yoy")
    signals = {
        "t10y2y": spread_signal(series.get("t10y2y"), "10 年 − 2 年"),
        "t10y3m": spread_signal(series.get("t10y3m"), "10 年 − 3 個月"),
        "sahm": {"value": sh, "state": None if sh is None else ("triggered" if sh >= 0.5 else "watch" if sh >= 0.3 else "normal")},
        "inflation": None if not cpi else {"value": cpi["value"], "basis": "核心 PCE" if latest.get("core_pce_yoy") else "核心 CPI",
                                           "state": "hot" if cpi["value"] >= 3 else "above" if cpi["value"] > 2.2 else "ontarget"},
        "fed_target": target,
    }
    if target and latest.get("cpi_yoy"):
        signals["real_rate"] = round((target[0] + target[1]) / 2 - latest["cpi_yoy"]["value"], 2)

    # 日資料只留近 5 年，避免檔案過大
    for k in ("fedfunds", "dgs3mo", "dgs2", "dgs10", "dgs30", "t10y2y", "t10y3m"):
        if series.get(k):
            series[k] = [x for x in series[k] if x[0] >= start_daily]

    out = {"generated_at": datetime.now(TPE).isoformat(timespec="seconds"), "mode": mode, "latest": latest,
           "signals": signals, "curve": curve, "series": series, "sources": SOURCES}
    DATA.mkdir(exist_ok=True)
    txt = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    OUT.write_text(txt, "utf-8")
    (DATA / "macro.js").write_text("window.__MACRO__=" + txt + ";", "utf-8")
    ok = sum(s["ok"] for s in SOURCES.values())
    say(f"完成：{ok}/{len(SOURCES)} 來源成功，{len(txt) // 1024} KB")


if __name__ == "__main__":
    main()
