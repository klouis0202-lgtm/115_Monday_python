## Context

本機 SQLite 的 Django Site 將 `127.0.0.1:8000` 同時用作站名和網域。allauth 讀取站名生成預設主旨前綴，共用純文字模板也會顯示站名和網域。課堂 Compose 的 `sync_classroom_site` 管理網站對外網域，郵件呈現應獨立於這項設定。

## Goals / Non-Goals

**Goals**

- 為 allauth 帳號郵件提供固定 ChessOracle 主旨前綴和品牌署名。
- 驗證信保留兩種郵件格式和既有驗證操作，密碼重設郵件保留重設碼和使用說明。
- 驗證連結式確認郵件沿用公開 HTTPS 請求的網域。

**Non-Goals**

- 寄件者信箱或 Resend 傳輸設定調整、Django Site 資料遷移、Cloudflare 路由調整、驗證與重設狀態流程改版。

## Decisions

### 固定帳號郵件主旨前綴

在 `config/settings/base.py` 設定 `ACCOUNT_EMAIL_SUBJECT_PREFIX` 為 `ChessOracle｜`，兩份自訂驗證主旨模板各保留用途文字。共用設定也涵蓋使用 allauth 預設主旨模板的密碼重設信。評估過更新 Django Site 的站名，該方案將收件者看到的品牌交由各部署資料決定，而且信件頁尾仍會顯示站台網域。

### 共用純文字郵件品牌

在專案內覆寫 `account/email/base_message.txt`，以 ChessOracle 提供可翻譯的問候與署名，保留子模板的 `content` 區塊並省略網域頁尾。評估過只覆寫密碼重設模板，但其他沿用共用模板的帳號通知仍會顯示部署位址。

`resend-signup-email-verification` 的「套用 ChessOracle 驗證視覺」維持原設計，註冊和後續驗證繼續使用自訂 HTML 與純文字，確保兩種格式皆有驗證資訊。同一變更的「集中 Resend API 寄信」維持以 Django 後端統一提交郵件，既有主旨與本文欄位可直接傳送。

### 公開 HTTPS 驗證連結

透過公開 HTTPS 請求測試 allauth 的連結生成與兩種郵件格式。既有流程會以請求建立絕對網址。保留路徑與驗證權杖，避免在模板替換來源網域或組裝連結。

## Implementation Contract

- 帳號郵件主旨以 `ChessOracle｜` 開頭且品牌只出現一次。註冊與後續驗證主旨分別為「ChessOracle｜驗證你的註冊信箱」和「ChessOracle｜驗證你的信箱」。
- 以本機 Site 產生純文字與 HTML 驗證碼郵件時，兩者皆有同一驗證碼、期限及輸入說明。重設郵件包含品牌、重設碼及輸入說明。這些主旨與內文均不得出現本機 Site 位址。
- 以公開 HTTPS 請求驗證連結式郵件的來源、確認路徑和權杖。純文字與 HTML 包含相同的公開確認網址。
- 變更範圍為 allauth 郵件呈現與公開請求下的確認連結驗收。寄送失敗仍由既有註冊與重設流程處理，測試使用本機郵件後端或模擬 Resend。

## Risks / Trade-offs

- 註冊模板保留原品牌時會重複前綴 → 直接驗證兩種主旨的完整字串。
- 覆寫共用模板會影響其他繼承它的帳號通知 → 保留 `content` 區塊及原有輸出條件，只調整共用問候與署名。
