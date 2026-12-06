## 1. 寄信傳輸

- [x] 1.1 集中 Resend API 寄信，提供 Django 後端並將信件欄位映射成 Resend JSON（Route Django mail through Resend HTTP API）。用模擬 HTTP 測試端點、寄件與收件欄位、CC、BCC、Reply-To、附件及純文字與 HTML 組合，並斷言只有取得郵件 ID 才計入寄出數。
- [x] 1.2 [after: 1.1] 讓 HTTP 拒絕、連線逾時、無郵件 ID 及批次部分失敗遵守 Django 的錯誤與 fail_silently 語意（Report delivery submission failures）。用模擬 HTTP 測試錯誤、逾時、計數及紀錄不含機密或正文。

## 2. 信箱驗證與內容

- [x] 2.1 保留 allauth 驗證流程（Verify email before local password access）。從 Django 註冊與登入入口驗證六位數、600 秒期限、第三次錯誤後停止、每流程兩次重寄及成功驗證，也涵蓋既有未驗證與已驗證的本地帳號，以及 Google 已驗證回呼。
- [x] 2.2 套用 ChessOracle 驗證視覺至 allauth 實際使用的註冊、後續驗證郵件與驗證碼頁（ChessOracle verification messages and page）。驗證 HTML 與純文字皆顯示相同驗證碼和期限，頁面延用帳號版型且呈現欄位、表單錯誤和允許的重寄控制。用窄視窗檢查信件與表單可讀性。
- [x] 2.3 [after: 1.2, 2.1, 2.2] 接上 Resend 後端並提供驗證寄信失敗的可重試回應（Verify email before local password access）。驗證初次寄送、既有帳號登入和重寄遇到 API 錯誤時仍為未驗證，使用者可重新開始或重試；以 Django 郵件入口測試生效後端。

## 3. 整合驗收

- [x] 3.1 [after: 2.3] 執行 python manage.py check 和帳號測試，驗證 Google 登入原有重新導向，以及從註冊到正確驗證碼的完整流程。以模擬 Resend 回應核對新設定與信件內容。
- [x] 3.2 [after: 3.1] 在約定的測試環境，用已確認的收件地址完成一次實際註冊驗收。記錄 Resend 已受理、信件收件與實際輸入驗證碼成功三項結果；若實收驗收仍待安排，明確記錄未核對的項目。
  - 以記憶體測試資料庫從註冊頁發出一封驗證信。Resend 回傳 HTTP 200，指定的 Gmail 帳號收到該信。將本次寄出的驗證碼送回驗證頁後，信箱標記為已驗證，測試使用者成功登入。
