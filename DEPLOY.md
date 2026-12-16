# DEPLOY.md — AI 投資決策中樞 部署與維運規則

> **2026-12-15 起的分工**：ai-hub 由開發端一手負責，從寫程式到部署上線都是開發端的事，不再經過 GitHub agent 轉手。
> 開工前先讀 `AGENT_LOG.md` 最上面幾筆。

## 0. 角色分工

| 誰 | 負責 | 不做 |
|---|---|---|
| **開發端**（Claude 的另一個 Project） | 整個 `chadhsu226/ai-hub` repo：程式、作品集首頁、部署推送、Pages、Actions 監看、`AGENT_LOG.md` | 不碰主站 `chadhsu226.github.io` |
| **GitHub agent**（Claude「My Github」Project） | 只維護主站首頁上的 AI hub 卡片（標題、介紹、連結），內容依 ai-hub repo 現況撰寫 | 不推送、不修改 ai-hub repo |
| **Sean** | 在 GitHub 網頁設定 Secrets（API 金鑰不經過任何 agent） | — |
| **GitHub Actions** | 排程抓資料，自動 commit `data/` | — |

## 1. Repo 與網址

- Repo：`chadhsu226/ai-hub`（public，`main` 分支，Pages 從根目錄 `/` 發布）
- 網址：`https://chadhsu226.github.io/ai-hub/`
- 主站只放一張連到上述網址的卡片
- Actions 盤中約每 10 分鐘 commit 一次 `data/`，所以 ai-hub 不能併進主站 repo

## 2. 網站結構（線上檔名 = 本機檔名）

| 檔案 | 內容 |
|---|---|
| `index.html` | **作品集首頁**：不設密碼，訪客直接看到作品卡片（2026-12-16 起）；卡片「更新時間」會讀 `data/dashboard.json` 的 `generated_at` |
| `showcase.html` | WORK 01「AI 投資決策中樞」，模擬資料，含導覽模式 |
| `index_v2.html` | WORK 02「市場天文台」，讀取 `data/` 的真實資料 |
| `macro.html` | WORK 03「總經儀表板」，讀取 `data/macro.json`（利率、通膨、失業率、殖利率曲線，倒掛亮燈） |
| `backtest.html` | WORK 04「策略績效回測站」，讀取 `data/bt/`，回測在瀏覽器端計算 |
| `crypto.html` | WORK 05「虛擬幣觀測站」，瀏覽器直連幣安公開 WebSocket（現貨 `stream.binance.com`，備援 `data-stream.binance.vision`；合約 `fstream.binance.com/market`），不讀 `data/`、不經 Actions |
| `dashboard.html` | 原版儀表板 v1.3.0，保留在線上，但不列在作品集 |
| `scripts/pipeline.py` | 資料管線（Actions 執行） |
| `scripts/macro.py` | 總經資料管線，接在 `pipeline.py` 之後執行；`data/macro.json` 未滿 6 小時就跳過，手動觸發 workflow 時強制更新。有 `FRED_API_KEY` 用 FRED，沒有就用財政部、BLS、紐約聯準會 |
| `scripts/backtest_data.py` | 回測站價格管線：Yahoo 日 K（2010 年起，21 檔，清單寫在檔案內 `TICKERS`），未滿 8 小時跳過。`data/bt/h/` 放今年以前的歷史（平常不變），`data/bt/r/` 放今年以來與股利（每天改寫），避免 repo 快速變大 |
| `.github/workflows/update-data.yml` | 排程：台北時間週一至五 08:00–14:59 每 10 分鐘，其餘時段每小時一次 |
| `data/*` | 由 **Actions** 產生並 commit，人和 agent 都不推送 |
| `DEPLOY.md`、`AGENTS.md`、`CLAUDE.md`、`AGENT_LOG.md`、`CHANGELOG.md`、`README.md` | 文件 |

**密碼**：作品集首頁不設密碼。`showcase.html`、`index_v2.html`、`macro.html`、`backtest.html`、`crypto.html`、`dashboard.html` 共用 sessionStorage 鍵 `aihub_gate_v1` 和同一個 `PW_HASH`（SHA-256），同一分頁解鎖一次即可。換密碼時這些檔案要一起換。只擋一般訪客，repo 和 `data/` 仍是公開的（Sean 已知）。

**新增作品**：在 `index.html` 的 `.grid` 裡照現有格式加一張 `<a class="card">`，並在 `AGENT_LOG.md` 記錄作品名稱、一句話介紹、檔名。GitHub agent 會依此更新主站卡片的介紹文字。

## 3. 部署流程

### 環境須知
- 你的 Project 要連結 `C:\Users\cchsu\Desktop\my github`。`token.txt` 在那裡，本專案在其中的 `AI hub\` 子資料夾。
- **掛載資料夾不能當 git 工作目錄**：橋接預設不能刪檔，git 會留下 lock 檔，而且操作很慢。一律在 `/dev/shm`（不要用 /tmp）fresh clone，在同一個 bash 呼叫內完成：clone → 複製檔案 → 驗證 → commit → push。`/dev/shm` 在呼叫之間不保留。
- token 絕不顯示在對話或輸出中，任何輸出都要用 `sed "s/$T/***/g"` 遮蔽。token 已有 `repo` 和 `workflow` 權限。
- commit author 用 `Claude (for Sean)`；email 用 GitHub noreply 地址（`<帳號ID>+chadhsu226@users.noreply.github.com`，ID 從 API 取得）。直接把 Sean 的 Gmail 寫進指令，會被隱私檢查擋下。

### 範本

```bash
set -e
T=$(tr -d '\r\n ' < "$HOME/mnt/my github/token.txt")
UID_=$(curl -s -H "Authorization: token $T" https://api.github.com/user | python3 -c 'import sys,json;print(json.load(sys.stdin)["id"])')
AE="${UID_}+chadhsu226@users.noreply.github.com"
S="$HOME/mnt/my github/AI hub"
W=/dev/shm/aihub_$$; rm -rf $W
git clone -q "https://x-access-token:$T@github.com/chadhsu226/ai-hub.git" $W 2>&1 | sed "s/$T/***/g"; cd $W

# 1) 只複製這次改的檔案（永遠不要複製 data/）
cp "$S/index_v2.html" index_v2.html

# 2) 驗證：HTML 以 </html> 結尾、<script> 開關數正確、最後一段 inline script 通過 node --check；py 能編譯
python3 - <<'PY'
import re,sys
for f in ['index_v2.html']:
    s=open(f,encoding='utf-8',errors='strict').read()
    assert s.rstrip().endswith('</html>'), f
    b=re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>',s,re.S)
    open('/dev/shm/_last.js','w').write(b[-1])
PY
node --check /dev/shm/_last.js
# python3 -m py_compile scripts/pipeline.py && rm -rf scripts/__pycache__

# 3) 只 add 指定檔案（不要 git add -A / git add .），確認沒有碰到 data/
git add index_v2.html AGENT_LOG.md
git diff --cached --name-only | grep -q '^data/' && { echo "data/ 不可推送"; exit 1; }
git -c user.name="Claude (for Sean)" -c user.email="$AE" commit -q -m "release: <簡述>"

# 4) 推送前先 rebase（Actions 隨時在 commit data/）
git pull -q --rebase && git push -q origin main 2>&1 | sed "s/$T/***/g"
git log --oneline -3
```

### 推送之後
1. 等約 40 秒，用 `curl "https://chadhsu226.github.io/ai-hub/<檔名>?cb=$(date +%s)"` 確認狀態碼 200，內容以 `</html>` 結尾
2. 若改了 `scripts/` 或 workflow：手動觸發一次 `update-data`
   `curl -X POST -H "Authorization: token $T" https://api.github.com/repos/chadhsu226/ai-hub/actions/workflows/update-data.yml/dispatches -d '{"ref":"main"}'`
3. 在 `AGENT_LOG.md` 最上面記一筆（可以和本次改動一起 commit）
4. 改好的檔案留在本機 `AI hub\` 資料夾，作為備份鏡像

## 4. 絕對不要

- 推送本機的 `data/`。線上的 `data/` 永遠比本機新，推上去會覆蓋新資料或造成衝突
- force push，會洗掉 Actions 的資料 commit
- 用 `git add -A` 或 `git add .`
- 把 API 金鑰寫進任何檔案或 commit
- 修改主站 `chadhsu226.github.io` repo（卡片由 GitHub agent 負責）

## 5. 驗收（每次部署後）

- 作品集首頁直接顯示作品卡片；各作品頁會先出現密碼畫面，解鎖前不載入 `data/`
- `data/dashboard.json` 的 `generated_at` 在盤中 30 分鐘內；`sources` 大多數為 `ok: true`
  - `fred:DGS10` 失敗是已知狀況（有 Yahoo ^TNX 備援）
  - `twse:MIS` 若失敗，代表證交所擋了 GitHub 機房，要回報 Sean（2026-11-16 首次部署時為 OK）
- Actions 最近的 `update-data` 為 success
- 可用 API 檢查：`https://api.github.com/repos/chadhsu226/ai-hub/actions/runs?per_page=5`

## 6. 例行監看

- Actions 連續失敗 → 打開 log，把錯誤整段回報 Sean
- 資料超過 2 小時沒更新（盤中）→ 檢查排程是否被停用（GitHub 對 60 天沒人推送的 repo 會停用排程，要到 Actions 分頁重新啟用）。GitHub 排程本來就常延遲，盤後間隔拉長屬正常
- repo 超過 500 MB → 回報 Sean，改成把資料推到獨立分支
