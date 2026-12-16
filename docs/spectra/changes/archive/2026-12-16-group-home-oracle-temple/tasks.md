## 1. 建立群組主頁結構

- [x] 1.1 群組頁首、雙欄與手機捷徑（Group home provides direct access to member actions）。在頁首呈現群組資訊、建立房間、多人試煉及成員／管理入口。排出左側棋譜與房間、右側聊天、通欄週榜的桌面次序，以及手機聊天和棋譜捷徑。驗證管理員和核准成員各自看到原有操作，既有通知錨點、房間清單操作和手機捷徑可以到達正確位置。
- [x] 1.2 [after: 1.1] 共享棋譜摘要沿用授權清單（Group home preview uses the existing shared-game access）。共享清單模板加入不影響外觀的群組和棋譜欄位標記。主頁以現有同源連結取得前三筆，完整清單入口常駐。驗證有四筆可見分享時只呈現前三筆及正確的重播連結，已失效的分享不出現，空清單、讀取失敗、轉址、群組標記不符及停用 JavaScript 時仍可使用完整清單入口。

## 2. 套用棋殿視覺與確認可用性

- [x] 2.1 [after: 1.2] 局部光源與棋殿元素（Group home identifies the weekly leaders from existing standings）。套用群組主頁專屬字體、面板與光效，將騎士放在群組名旁、小羽翼放在試煉入口、金邊放在主要操作及選中狀態，王冠與光環放在榜首。檢視寬版及手機畫面，確認光效集中且聊天、棋譜及表單有純色底。檢查測試資料為 1、1、3 名時只有兩位首位有王冠，結算中與空榜維持原狀態。
- [x] 2.2 [after: 2.1] 窄版內容可讀（Narrow group home preserves readable content and controls）。單欄版讓長棋譜名、姓名、聊天網址、表單與週榜在欄內換行，大圖隨欄寬縮放，整列棋譜連結可觸控。以 320 CSS px 和寬於既有桌面切換點的實際畫面檢查。手機無橫向捲動，週榜資訊完整，聊天放大往返保有草稿、附件與焦點。
  - spectra-exclude: group-home-presentation / Long content fits a narrow viewport | 單一頁面的瀏覽器排版與斷行，使用 320 CSS px 的 Chrome 實際檢查。
- [x] 2.3 [after: 2.2] 確認群組原有入口和行為。執行群組成員、聊天、共享棋譜及週榜的既有測試，並檢查前端變更範圍。驗證首頁、其他內頁與後端維持原樣，原有路由、權限、資料及表單操作可用。

實作完成後依專案指示執行 Spectra Verify 與相關測試。通過後檢查 Compose 的建置範圍並更新受影響服務，分開記錄驗證結果與 Docker 健康狀態。
