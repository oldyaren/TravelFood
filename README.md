# 李興鋒（字涯任）｜Full-Stack 全端開發工程師（實作作品集）

> 結合 **20 年空軍專案紀律與系統維運邏輯**，擅長標準作業流程（SOP）拆解、問題排查與跨單位協作。  
> 勞動部勞動力發展署中彰投分署轉職期間，從「僅具備基礎上網與文書處理」起步，透過高強度實作訓練，累計親手撰寫 **54 個 HTML 頁面、15 支 Python 程式、4 個 Flask 後端應用與 PHP/SQL 資料庫專案**。目前專注於 **Mobile-First RWD 切版**、**Vue 3 / Axios 前端互動**，以及 **Python Flask / SQLite CRUD 系統整合**。

* 🌐 **作品集總覽首頁（支援作品截圖放大檢視與導覽）：** https://oldyaren.github.io/TravelFood/
* 📄 **完整 SPA 互動式履歷：** https://oldyaren.github.io/TravelFood/1151103-SPA-Resume.html

---

## 📊 轉職實作量化成果（從 0 到全端系統整合）

* **前端切版與響應式設計（54+ HTML 檔案）：** 熟悉 HTML5 / CSS3 / Bootstrap 5，實作過政府 OpenData 串接、RegExp 表單即時驗證，以及手機優先（Mobile-First）卡片化自適應排版。
* **現代前端框架與非同步串接（Vue 3 + Axios）：** 導入 Vue 3 資料驅動與 `computed` / `watch` 狀態管理，搭配 Axios、Fetch API 與 jQuery AJAX 完成前後端資料即時渲染。
* **後端 API 與資料庫整合（15 Python + 4 Flask + PHP/SQL）：** 獨立完成 4 個 Flask 專案（涵蓋角色權限控管概念與 RESTful API），並具備 **SQLite** 與 **PHP + MySQL (phpSQL)** 的完整 CRUD（新增、查詢、修改、刪除）開發經驗。

---

## 🛠️ 核心實作專案

### 1. NexusERP 產品與庫存管理系統（前後端 CRUD 整合）
* **線上即時操作：** https://oldyaren.github.io/TravelFood/nexuserp.html *(無需安裝環境即可直接測試)*
* **專案亮點與工程細節：**
  * **業務數據視覺化：** 整合 4 項核心資產 KPI 統計、低庫存自動警示、表頭即時篩選與分頁功能。
  * **標準 RESTful API：** 後端採用 **Python Flask + SQLite** 實作 `GET / POST / PATCH / DELETE` 資料存取。
  * **高可用容錯機制：** 內建**雙模式自動降級**——偵測無後端環境時自動切換瀏覽器 `LocalStorage` 運行，確保面試展示與線上操作 **0 報錯、不中斷**。

![NexusERP 系統畫面](nexuserp.png)

### 2. Vue 3 + Axios 會員權限與代辦管理模組（前後端驗證架構）
線上互動預覽（待換電腦補齊無後端降級模式後，刪掉此行前後的註解符號即可公開）：
* **線上即時操作：** https://oldyaren.github.io/TravelFood/1151210-Vuejs-todos-use-member.html *(內建無後端展示降級模式，免安裝即可測試登入與權限)*

* **技術架構亮點：**
  * **登入憑證與安全控管：** 運用 Axios 串接 `/member/login`、`/member/checktoken`、`/member/logout` API，整合 `Cookie` 與 `LocalStorage` 雙重保存 `Auth-Token`，並處理 `401` 未授權自動登出防護。
  * **角色分級與表單防呆：** 依據後端回傳 `role` 動態切換權限標籤（如 `admin`），並透過 Vue 3 `watch` 結合正規表達式（RegExp）進行帳號密碼即時驗證。

![Vue 3 會員權限代辦系統畫面](1151210-Vuejs-todos-use-member.png)

---

## 🗂️ 精選實戰作品一覽
> 點擊右側「線上預覽」即可直接操作體驗；若需點擊放大作品截圖，歡迎至 [作品集總覽首頁](https://oldyaren.github.io/TravelFood/) 瀏覽。

| 作品名稱 | 解決痛點與技術重點 | 線上預覽 |
| :--- | :--- | :--- |
| **Vue 3 即時任務代辦清單** | Vue 3 響應式綁定、`computed` 計算未完成筆數與狀態頁籤篩選、雙擊即時編輯 | [線上預覽](https://oldyaren.github.io/TravelFood/1151210-Vuejs-todos.html) |
| **SPA 互動式個人履歷** | Bootstrap 5、WOW.js 動態效果與手機版導覽設計，單頁流暢呈現經歷 | [線上預覽](https://oldyaren.github.io/TravelFood/1151103-SPA-Resume.html) |
| **OpenData 地方美食渲染** | JavaScript ES6、Fetch API 與 jQuery 串接政府開放資料即時渲染 | [線上預覽](https://oldyaren.github.io/TravelFood/1150929-javascript-travelfood-ai01.html) |
| **AJAX RWD 自適應表格** | jQuery AJAX 非同步載入資料，搭配 CSS `attr(data-th)` 解決手機看寬表格破版問題 | [線上預覽](https://oldyaren.github.io/TravelFood/1151006-table.html) |
| **多欄位即時驗證表單** | RegExp 正規表達式即時防呆，結合 LocalStorage 防止表單誤關遺失 | [線上預覽](https://oldyaren.github.io/TravelFood/1151015-ch8-forms-EX01.html) |

![OpenData 作品預覽](images/s08-2.png)

---

## 🧰 技術棧（Tech Stack）

* **前端開發與框架：** HTML5 / CSS3（Mobile-First RWD）/ Bootstrap 5 / JavaScript (ES6+) / **Vue 3** / **Axios** / jQuery / AJAX / Fetch API
* **後端與資料庫：** Python / **Flask**（RESTful API、Flask-CORS、`.venv` 虛擬環境）/ **SQLite** / **PHP + SQL (MySQL)**
* **開發工具與協作：** Git / GitHub / GitHub Pages / VS Code / Chrome DevTools 除錯 / AI 輔助開發與重構

---

## 📫 聯絡方式（歡迎面試邀約與技術交流）

* **Email：** glutton14@gmail.com
* **LINE：** https://line.me/ti/p/M__oAG0E90