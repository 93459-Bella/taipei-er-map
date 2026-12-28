# 大臺北急診地圖（GitHub Pages 版）

這是「大臺北急診地圖」的公開即時版：網站放在 GitHub 免費空間，
GitHub 的排程機器人每 15 分鐘自動去健保署抓一次急診即時資料更新網站。
不用資訊室、不用花錢，設定一次之後它自己跑，你只要把網址存成書籤。

內容：萬芳主角帶、資訊解讀、地圖（圓圈大小＝等候住院人數）、
雙北南區 6 家與大臺北醫學中心 9 家排行（可切換等候住院人數／每百床等候住院）、
各院病床空床明細、各院品質指標與護病比表。
資料來源為健保署「重度級急救責任醫院急診即時訊息」，約每 15 分鐘更新一版。

---

## 上線步驟（約 10 分鐘，只做一次）

### 第 1 步：註冊 GitHub 帳號

1. 打開 https://github.com/signup
2. 用你的 email 註冊，設定帳號名稱（英文或數字，之後網址會用到，例如 `bella-chu`）
3. 到信箱點驗證信完成註冊

### 第 2 步：建立公開儲存庫（repository）

1. 登入後點右上角「＋」→「New repository」
2. Repository name 填 `taipei-er-map`（也可以自訂，網址會跟著變）
3. 選 **Public**（公開）——免費排程與免費網站空間需要公開儲存庫，
   裡面只有公開資料與版面程式，沒有你的個資
4. 其他選項不用勾，直接按「Create repository」

### 第 3 步：上傳檔案

在新建好的儲存庫頁面，點「uploading an existing file」連結
（或 Add file → Upload files），把這個資料夾裡的檔案拖進去：

- `index.html`
- `data.json`
- `README.md`
- `scripts/fetch_er.py`（先拖 `scripts` 資料夾，或拖檔案後再改路徑，見下）
- `.github/workflows/update.yml`（見下方注意事項）

拖完按下方綠色「Commit changes」。

> **`.github` 資料夾的注意事項**
> `.github` 是開頭有一個點的資料夾，在 Windows／Mac 的檔案總管裡可能被隱藏，
> 網頁拖放也常常漏掉它。這個資料夾裡的 `update.yml` 是每 15 分鐘自動抓資料的排程，
> 沒上傳的話網站不會自動更新。兩個做法擇一：
>
> **做法 A（逐檔建立，不用找隱藏資料夾）**
> 1. 在儲存庫頁面點 Add file → Create new file
> 2. 檔名欄位直接輸入 `.github/workflows/update.yml`
>    （輸入斜線時 GitHub 會自動建資料夾）
> 3. 把本套件 `.github/workflows/update.yml` 的內容複製貼上
> 4. 按「Commit changes」
> 5. `scripts/fetch_er.py` 也可以用同樣方法建立
>
> **做法 B（GitHub Desktop）**
> 安裝 GitHub Desktop（https://desktop.github.com），
> 把整個資料夾複製進儲存庫資料夾後按 Commit、Push，隱藏資料夾會一起上去。

### 第 4 步：開啟網站（GitHub Pages）

1. 在儲存庫頁面點上方「Settings」
2. 左邊選單點「Pages」
3. Source 選「Deploy from a branch」
4. Branch 選 `main`、資料夾選 `/ (root)`，按「Save」
5. 等 1–2 分鐘，頁面上方會出現你的網址：
   `https://<你的帳號>.github.io/taipei-er-map/`

### 第 5 步：開啟排程的寫入權限

排程機器人要把新資料寫回儲存庫，需要開權限：

1. Settings → 左邊選單「Actions」→「General」
2. 捲到最下方「Workflow permissions」
3. 選 **Read and write permissions**，按「Save」

### 第 6 步：手動跑一次驗證

1. 點儲存庫上方「Actions」分頁
   （第一次進去若出現啟用按鈕，點「I understand my workflows, go ahead and enable them」）
2. 左邊點「更新急診資料」→ 右邊「Run workflow」→ 綠色「Run workflow」
3. 等約 1 分鐘，出現綠色勾勾表示抓取成功
4. 打開你的網站網址，右上角「資料時間」應該是最近 15 分鐘內的時間

之後排程每 15 分鐘自動跑，不用再管它。

---

## 如何確認資料有在更新

- 網站右上角顯示「資料時間」，正常情況落後現在時間 15–30 分鐘內
  （健保署本身每 15 分鐘一版，加上排程與快取延遲）
- Actions 分頁可以看到每一次排程的執行紀錄，綠色勾勾＝成功
- 儲存庫裡的 `data.json` 會不斷出現新的 commit，時間就是最近一次更新

## 常見問題

**Q：資料時間停住沒更新？**
先看 Actions 分頁最近一次執行是否失敗（紅色叉叉）。
點進去看 log：若寫「全部來源失敗」，通常是健保署或備援來源暫時連不上，
下一輪排程會自動重試，網站會保留上一筆資料並在右上角標示已多久未更新，不會顯示假數字。

**Q：排程沒有準時每 15 分鐘跑？**
GitHub 排程是「盡力而為」，尖峰時可能延遲數分鐘到十幾分鐘，屬正常現象。
健保署資料本身也是 15 分鐘一版，所以畫面落後 15–30 分鐘都算即時範圍。

**Q：聽說排程會被自動停用？**
GitHub 規定：公開儲存庫若 60 天沒有任何活動，排程會被停用。
本套件每 15 分鐘更新 `data.json` 並提交，儲存庫一直有活動，原則上不會觸發；
但若資料長時間沒變化導致沒有 commit，或你手動停用了 Actions，
記得偶爾打開 Actions 分頁看一眼；若看到排程被停用的提示，按「Enable workflow」即可恢復。

**Q：網站打開還是舊畫面？**
GitHub Pages 有約 10 分鐘快取，剛更新完可能要等一下，
或按 Ctrl+F5（Mac：Cmd+Shift+R）強制重新整理。

**Q：病床空床和品質指標會自動更新嗎？**
不會，那兩層是內建基準資料：病床空床為各醫院官網病床標示（資料日期見各院明細，
未取得標示「未取得」），品質指標為 115 年第一季、三班護病比與占床率為 115 年 10 月。
需要更新時請米兔產生新版 `index.html` 再上傳覆蓋即可。

**Q：可以改網址名稱嗎？**
網址由「帳號名稱＋儲存庫名稱」組成。想改就到 Settings 改儲存庫名稱，
網址會跟著變，舊網址失效。

**Q：原本 Muse 的公開連結要刪嗎？**
不用刪，兩邊互不影響。等這個 GitHub 版確認即時後，
建議把 Muse 公開連結取消發布，避免別人看到舊數字；Muse 私人版照常即時，不受影響。

---

## 檔案說明（給之後維護的人）

| 檔案 | 用途 |
|---|---|
| `index.html` | 網站本體（單檔，含版面、醫院座標、病床與品質基準資料） |
| `data.json` | 最新一版急診資料，由排程自動更新，勿手動編輯 |
| `scripts/fetch_er.py` | 抓資料程式：先抓健保署官方接口，失敗改抓公開彙整備援，全部失敗保留舊資料 |
| `.github/workflows/update.yml` | 每 15 分鐘排程設定 |
| `README.md` | 本說明 |
