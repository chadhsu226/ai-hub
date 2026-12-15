# AGENT_LOG — 異動日誌

> 每次改動後在最上方新增一筆：日期 — agent — 標題；內容寫做了什麼、為什麼、動到的檔案、commit。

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
