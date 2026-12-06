## Context

config/settings/base.py 的工作目錄設定已指定 allauth 強制信箱驗證與數字驗證碼。預設寄信後端經 SMTP 連到 Resend。測試腳本使用 requests 呼叫 Resend HTTP API，正式應用程式仍需接到 Django 的寄信入口。帳號頁已有 ChessOracle 品牌與深色版型。

## Goals / Non-Goals

**Goals**

- 讓新註冊者與既有未驗證的本地密碼使用者完成信箱驗證。
- 以 Resend HTTP API 寄送 Django 郵件，呈現 ChessOracle 驗證信及驗證頁。

**Non-Goals**

- Google OAuth 憑證輪替、既有帳號批次改寫與 Celery 郵件佇列屬於獨立變更。

## Decisions

### 保留 allauth 驗證流程

沿用 allauth 的登入階段、驗證碼、重寄與速率限制。維持目前設定的六位純數字、600 秒有效、三次錯誤上限、兩次重寄上限。所有數值來自目前設定。保留預設帳號枚舉防護。既有未驗證的本地帳號在下次登入完成驗證，資料庫原有驗證狀態用於判斷。Google 已由上游確認的信箱沿用 allauth 社群登入分支。自製驗證服務會重複帳號狀態與嘗試次數管理。

### 集中 Resend API 寄信

由 apps/accounts/email_backend.py 提供 Django 郵件後端，以 Django 的 send_messages 介面承接帳號郵件與其他呼叫者。使用既有 requests 依賴呼叫 POST /emails，沿用 RESEND_API_KEY、RESEND_FROM_EMAIL 與 EMAIL_TIMEOUT，並把 HTML 和純文字替代內容放入同一封信。Django 郵件的收件者、CC、BCC、Reply-To 與附件等受支援欄位，依 Resend 契約映射。只有 API 回傳成功與郵件 ID 才計入寄出數。保留 fail_silently 語意。以 SMTP 或只替換 allauth adapter 寄送，都無法同時滿足 API 與全站 Django 郵件的一致入口。

### 套用 ChessOracle 驗證視覺

在 templates/account/email/ 覆寫 email_confirmation_signup 與 email_confirmation 的主旨、純文字和 HTML 變體。沿用 templates/allauth/layouts/base.html 的品牌設定。信件 HTML 使用行內樣式，以 #0c0913 為背景、#191321 為卡片、#f1ecfa 為文字、#c4a0ff 強調驗證碼。驗證碼以一段可選取的文字呈現。純文字與 HTML 同時保留驗證碼、期限及回到原頁輸入的說明。以 templates/account/confirm_email_verification_code.html 銜接現有帳號版型與 allauth 表單、CSRF、錯誤及重寄控制。站內 CSS 提供視覺參照，信件藉由行內樣式適應郵件客戶端。

## Implementation Contract

- 新註冊與既有未驗證本地帳號進入 allauth 驗證流程，正確且有效的驗證碼使信箱成為已驗證。已驗證的本地帳號和 Google 已驗證信箱能登入。
- 後端對外送出 Resend 的 from、to、subject、text、html 等欄位；有效 API 回應增加寄送計數。逾時、拒絕及缺少郵件 ID 的回應依 Django 例外與 fail_silently 契約處理。紀錄允許追蹤的狀態與類型，排除密鑰、驗證碼和郵件正文。同一次寄送的重試若有實作，沿用相同 Idempotency-Key；使用者主動重寄屬於新的寄送。
- 驗證寄信失敗須提供可重試提示，保持未驗證及未登入狀態。實作時檢查 allauth 初次寄送及重寄儲存階段的順序，僅在應用程式邊界補足失敗回應；重試須能透過原流程或重新登入啟動。
- 以模擬 HTTP 驗證傳輸與失敗；以 Django 原有入口驗證註冊、既有登入、Google 分支、重寄上限及頁面與郵件內容。使用 python manage.py check 與帳號測試回歸驗證。實際收信驗收另由已明確指定的收件地址發起。
- 範圍涵蓋 Django 郵件傳輸、信箱驗證信及驗證碼頁。Google Console、DNS、歷史資料批次處理、其他郵件版型與測試腳本各自沿用現有操作方式。

## Risks / Trade-offs

- Resend 或網路故障會延遲註冊。以明確逾時與可重試畫面處理，驗證狀態依實際輸入更新。
- 既有未驗證者需要存取原信箱。上線前確認寄件網域與測試信箱可正常收信，以避免現有使用者卡在驗證階段。
- 環境部署先確認兩個 Resend 變數，再啟用 API 後端。回滾以部署前版本為單位，保留已取得的信箱驗證狀態。
