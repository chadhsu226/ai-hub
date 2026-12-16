# AGENT_LOG — 異動日誌

> 每次改動後在最上方新增一筆：日期 — agent — 標題；內容寫做了什麼、為什麼、動到的檔案、commit。

## 2026-12-16 — Claude（開發端）— 作品集首頁拿掉密碼閘門
- 做了什麼：
  - `index.html` 移除密碼畫面（表單、樣式與驗證程式），訪客打開就直接看到作品卡片；不再在首頁寫入 sessionStorage
  - 各作品頁（showcase、index_v2、macro、backtest、crypto、dashboard）的密碼閘門完全沒動，仍共用 `aihub_gate_v1`／同一 `PW_HASH`，同一分頁在任一作品頁解鎖一次即可
  - 首頁 WORK 02 卡片的「更新時間」照舊讀 `data/dashboard.json` 的 `generated_at`，現在打開首頁就會發出。評估後保留：內容都是公開市場行情、新聞與模型輸出，沒有金鑰或個資，而且 repo 與 `data/` 本來就是公開的（任何人都能直接打開這個網址）；代價只是每次多下載約 100 KB
  - `DEPLOY.md` 結構表、密碼說明與驗收項目同步更新
- 為什麼：Sean 希望訪客不用密碼就能看到作品集，作品本身仍維持限定存取
- 動到的檔案：index.html、DEPLOY.md、AGENT_LOG.md
- 作品名稱與檔名都沒變；主站卡片如果有寫「需密碼」之類的字樣，可改成「作品集首頁公開瀏覽，各作品需密碼」

## 2026-12-15 — Claude（開發端）— 新作品 WORK 05「虛擬幣觀測站」上線
- **新作品**：WORK 05「虛擬幣觀測站」（Crypto Pulse），檔名 `crypto.html`，網址 https://chadhsu226.github.io/ai-hub/crypto.html
- **一句話介紹（給主站卡片）**：瀏覽器直連幣安即時行情，報價、K 線、盤口與大單逐筆跳動，像看盤軟體一樣的繽紛虛擬幣看盤牆。
- 做了什麼：
  - 瀏覽器直接連幣安公開、免金鑰的 WebSocket，不經 GitHub Actions、不讀 `data/`。現貨：12 檔（BTC、ETH、SOL、BNB、XRP、DOGE、ADA、AVAX、LINK、SUI、TRX、LTC）逐筆成交、全市場 miniTicker、焦點標的 20 檔深度與 K 線；合約：全市場標記價格／資金費率與強平單
  - 畫面：跑馬燈、6 個 KPI（全市場 24h 成交額、上漲／下跌家數、BTC 每秒筆數、大單筆數、多空爆倉金額、資金費結算倒數）、12 檔報價牆（跳動尾數標亮、漲跌閃光、1 小時迷你走勢、大單時卡片發光）、即時 K 線（1 分到日線、MA7／MA25、十字線讀值，逐筆成交即時推動最後一根）、訂單簿階梯＋買賣力道＋深度圖、即時成交流（$50K 以上標大單）、大單雷達（門檻 5 萬／10 萬／25 萬／100 萬美元，泡泡依金額大小冒出，爆倉以虛線圈標示）、資金費率（依各幣結算週期年化）、成交額前 30 大 24h 漲跌熱力圖、市場寬度環圖與漲跌幅前五。點報價牆、熱力圖、排行或費率列可切換焦點標的
  - 預設紅漲綠跌，可切換綠漲紅跌（記在 localStorage）；「動態」開關，系統開了「減少動態效果」時預設關閉
  - 斷線自動重連（指數退避、20 秒無訊息視為斷線、輪替備援端點 stream.binance.com:9443 → :443 → data-stream.binance.vision；REST 備援 data-api.binance.vision）；連不上時顯示提示。合約 WebSocket 連不上時，資金費率改用 REST 每分鐘更新
  - 共用密碼閘門（`aihub_gate_v1`／同一 `PW_HASH`），解鎖前不連線
  - `index.html` 作品集新增 WORK 05 卡片；`DEPLOY.md` 結構表與密碼清單補上新檔案
- 為什麼：Sean 想要一個像看盤軟體一樣一直跳動、風格繽紛絢麗的虛擬幣觀測站（氛圍參考 omniquant.trade，但版面與設計為原創）
- 注意：幣安合約行情的 WebSocket 舊路徑（`fstream.binance.com/stream`）已不再推送資料，要用 `fstream.binance.com/market/stream`。美國 IP 連 stream.binance.com 會被擋，會自動退到 data-stream.binance.vision（合約部分可能無法使用）
- 動到的檔案：crypto.html（新）、index.html、DEPLOY.md、AGENT_LOG.md

## 2026-12-15 — Claude（開發端）— 總經儀表板：圖表重播與指標說明卡
- 做了什麼：
  - 每張圖右上角加「↻ 重播」按鈕，頁首加「重播動畫」一次重播燈號、數字和所有圖表（先前只有利差圖切換分頁時會重畫，其他圖只播一次）
  - 四個燈號、八張數字卡和各圖表標題旁的 ⓘ 加上說明卡：是什麼、怎麼看、參考區間（色點標示），最後一行依最新資料說明目前落在哪個區間。桌機滑鼠移過顯示，手機點一下開、點 × 或空白處關閉。涵蓋 10Y−2Y、10Y−3M、Sahm 規則、CPI、核心 CPI、核心 PCE、聯邦基金利率、失業率、2 年／10 年期公債、實質政策利率，以及四張圖的讀法
  - 實質政策利率卡的文字改成與說明卡一致的分級（0～1 接近中性）
- 為什麼：Sean 反映其他圖動畫只跑一次，也希望游標移過指標時有說明，幫助讀懂數據（例如核心 CPI 是什麼、失業率 4% 高不高）
- 動到的檔案：macro.html、AGENT_LOG.md
- 作品名稱與檔名都沒變，主站卡片不需更新

## 2026-12-15 — Claude（開發端）— 總經儀表板（macro.html）加上動畫
- 做了什麼：
  - 燈號改成呼吸燈：綠燈慢（約 4.4 秒一個循環）、黃燈中速、紅燈快（1.5 秒），亮度與光暈一起起伏，每顆起始相位錯開，不會同步閃；紅燈和黃燈外圈加上漣漪擴散，燈號卡片依狀態帶淡淡的底色
  - 進場動畫：燈號、KPI、圖表卡片依序浮現；燈號與 KPI 數字從 0 滾到實際值（保留正負號、小數位數與單位）
  - 圖表：捲到時折線由左到右描出，倒掛紅色區與虛線隨後淡入；殖利率曲線各期限的點依序彈出；利差、利率、通膨、失業率圖的最新一點加上脈動光圈；更新時間旁加上即時綠點
  - 系統開了「減少動態效果」的使用者會自動關閉所有動畫
- 為什麼：Sean 覺得總經儀表板有點死板，希望有呼吸燈之類的動畫
- 動到的檔案：macro.html、AGENT_LOG.md
- 作品名稱與檔名都沒變，主站卡片不需更新

## 2026-12-15 — Claude（開發端）— 新作品 WORK 04「策略績效回測站」上線
- **新作品**：WORK 04「策略績效回測站」（Strategy Backtest Lab），檔名 `backtest.html`，網址 https://chadhsu226.github.io/ai-hub/backtest.html
- **一句話介紹（給主站卡片）**：自選標的與策略參數，即時回測均線、KD、布林通道等常用策略，看報酬、最大回撤、夏普與勝率。
- 做了什麼：
  - 資料方案：瀏覽器不能直接抓 Yahoo（CORS），所以由 GitHub Actions 定時抓一份常用標的清單存進 `data/bt/`。新增 `scripts/backtest_data.py`，抓 21 檔日 K（2010 年起）：台股 ^TWII、0050、006208、0056、00878、2330、2317、2454、2308、2382、2881、2603；美股 SPY、QQQ、TLT、GLD、AAPL、MSFT、NVDA、TSLA；BTC-USD。價格已還原分割，股利另存，前端可選「還原權息」；未收盤的當日 K 棒會丟掉
  - 為了不讓 repo 每天長一大包：今年以前的歷史放 `data/bt/h/`（只有遇到回溯調整才改寫，首次約 3.8 MB），今年以來與股利放 `data/bt/r/`（每天改寫，共約 300 KB）
  - `update-data.yml` 再加一步執行 `backtest_data.py`（`continue-on-error`），未滿 8 小時自動跳過，手動觸發 workflow 時強制更新
  - `backtest.html`：共用密碼閘門；策略有均線交叉（SMA/EMA）、KD、布林通道（均值回歸／突破）、RSI、MACD（可加零軸濾網）、通道突破（海龜）、買進持有；可設期間、初始資金、手續費、交易稅（依台股個股／ETF、美股、加密貨幣自動帶預設）、滑價、停損、無風險利率。收盤判斷、隔日開盤成交、只做多、全額進出。指標：總報酬、CAGR、年化波動、夏普、索提諾、最大回撤與期間、卡瑪、勝率、獲利因子、平均持有天數、持倉比例；圖表：價格與買賣點（含指標副圖）、權益曲線對買進持有、回撤、年度報酬、月報酬熱圖、交易明細、雙參數掃描熱圖（點格子套用）
  - 驗證：0050 近 10 年買進持有（還原權息）與 Yahoo adjclose 報酬一致（537.9% vs 537.1%，差在手續費）
  - `index.html` 作品集新增 WORK 04 卡片；`DEPLOY.md` 結構表補上新檔案
- 為什麼：Sean 要在 ai-hub 新增策略回測作品
- 要加標的：改 `scripts/backtest_data.py` 的 `TICKERS`，推送後手動觸發一次 update-data
- 動到的檔案：backtest.html（新）、scripts/backtest_data.py（新）、.github/workflows/update-data.yml、index.html、DEPLOY.md、AGENT_LOG.md

## 2026-12-15 — Claude（開發端）— 新作品 WORK 03「總經儀表板」上線
- **新作品**：WORK 03「總經儀表板」（Macro Dashboard），檔名 `macro.html`，網址 https://chadhsu226.github.io/ai-hub/macro.html
- **一句話介紹（給主站卡片）**：美國總經一頁看懂：聯邦基金利率、通膨、失業率與殖利率曲線，利差倒掛時亮紅燈。
- 做了什麼：
  - 新增 `scripts/macro.py`，輸出 `data/macro.json`／`macro.js`。殖利率曲線一律用美國財政部官方資料；有 `FRED_API_KEY` 時用 FRED API 抓聯邦基金利率、CPI、核心 CPI、核心 PCE、失業率、1990 年起的月利差與 NBER 衰退期間；沒有金鑰時改用紐約聯準會 EFFR 與 BLS（CPI、核心 CPI、失業率，約 10 年）
  - `update-data.yml` 在主管線後加一步執行 `macro.py`（`continue-on-error`，不影響主管線）；`macro.json` 未滿 6 小時自動跳過，手動觸發 workflow 時強制更新
  - `macro.html`：共用密碼閘門（`aihub_gate_v1`／同一 `PW_HASH`），四個燈號（10Y−2Y、10Y−3M 倒掛亮紅燈、解除倒掛亮黃燈；Sahm 衰退規則；核心通膨對 2% 目標）、KPI、殖利率曲線（最新／1 個月前／1 年前）、利差圖（倒掛區紅色填色，有 FRED 金鑰時可切換 1990 年起並顯示衰退陰影）、利率、通膨、失業率圖
  - `index.html` 作品集新增 WORK 03 卡片；`DEPLOY.md` 結構表補上新檔案
- 為什麼：Sean 要在 ai-hub 新增總經儀表板作品
- 已知狀況：fred.stlouisfed.org 的免金鑰 CSV 會擋自動化連線（GitHub 機房與本機都逾時，這也是 WORK 02 `fred:DGS10` 一直失敗的原因），repo 目前沒有 `FRED_API_KEY` secret，所以先以官方來源備援模式上線。Sean 若在 GitHub Secrets 加上免費的 `FRED_API_KEY`，總經儀表板會自動切換成 FRED 模式（多出核心 PCE 與 1990 年起的利差歷史），WORK 02 的 10 年期殖利率也會改回 FRED
- 動到的檔案：macro.html（新）、scripts/macro.py（新）、.github/workflows/update-data.yml、index.html、DEPLOY.md、AGENT_LOG.md

## 2026-12-15 — Claude（開發端）— showcase.html 加上密碼閘門
- 做了什麼：`showcase.html`（WORK 01「AI 投資決策中樞」）加上密碼閘門，與作品集首頁、`index_v2.html`、`dashboard.html` 共用同一個 `PW_HASH` 和 sessionStorage 鍵 `aihub_gate_v1`，同一分頁解鎖一次即可。解鎖前不啟動模擬、開機動畫與導覽；主程式區塊改成 `startShowcase()`，通過驗證才呼叫
- 為什麼：Sean 決定補上交接時的待辦，避免直接用網址繞過作品集首頁的密碼
- 動到的檔案：showcase.html、AGENT_LOG.md
- 作品名稱與檔名都沒有變動，主站卡片不需更新

## 2026-12-15 — Claude（GitHub agent）— ai-hub 交接給開發端
- 做了什麼：改寫 `DEPLOY.md`（新分工、完整部署 SOP），新增 `AGENTS.md`、`CLAUDE.md`、本檔；`CHANGELOG.md` 標註 v1.3.0 已上線，並說明之後以本檔為主要紀錄。本機 `AI hub\` 資料夾的檔名改成和線上一致：原本機 `index.html` 改名為 `dashboard.html`，`site\index.html` 移回 `index.html`，並刪除已失效的 `site\`、`REQUEST_password-gate.md`、`NOTE_site-structure.md`
- 為什麼：Sean 決定 ai-hub 全權交給開發端，GitHub agent 只維護主站卡片，省掉 CHANGELOG 轉手（之前 v1.3.0 曾漏同步，也曾發生檔名對不上）
- 動到的檔案：DEPLOY.md、AGENTS.md、CLAUDE.md、AGENT_LOG.md、CHANGELOG.md
- 交接時的線上狀態：作品集首頁 `index.html`（密碼閘門）→ WORK 01 `showcase.html`、WORK 02 `index_v2.html`；`dashboard.html` 保留在線上但不列出。Actions 排程正常（最近一次 2026-12-15 10:15 success）
- 待辦（給開發端）：`showcase.html` 尚無密碼閘門，要不要補由 Sean 決定

## 2026-12-11 — Claude（GitHub agent）— 作品集首頁上線
- 做了什麼：`index.html` 改為作品集首頁（密碼閘門 + 兩張作品卡）；新增 `showcase.html`、`index_v2.html`；原版儀表板改名 `dashboard.html`；同步 v1.3.0 的 `scripts/pipeline.py`
- 為什麼：Sean 要「先輸入密碼，進入後是作品集」
- Commit：6efa7f0

## 2026-11-16 — Claude（GitHub agent）— 首次部署與 v1.1.0
- 建立 repo、設定 Pages 與 Actions 權限，首次部署 v1.0.0（491c70b），同步 v1.1.0 密碼畫面（03decd8）
