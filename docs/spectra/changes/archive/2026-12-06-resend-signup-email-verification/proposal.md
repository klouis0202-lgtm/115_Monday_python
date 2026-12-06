## Why

ChessOracle 要求使用者驗證信箱後才能用本地密碼登入。工作目錄已配置 allauth 驗證碼，仍需以 Resend HTTP API 接通應用程式郵件，並讓驗證信及操作頁延續 ChessOracle 的品牌與語言。

## What Changes

- 啟用並驗證 allauth 的註冊驗證碼流程。**BREAKING**：既有未驗證信箱的帳號在下次以本地密碼登入時也須驗證。
- 將 Django 的寄信後端切換為 Resend HTTP API，沿用既有環境變數與 ChessOracle 寄件者。
- 提供繁體中文、深紫色系的註冊與補驗證郵件，包含 HTML 與純文字，並讓驗證碼頁沿用站內帳號版型。
- 以實際註冊入口驗證成功、錯誤、過期、重寄及寄送失敗情境，並確認已驗證的 Google 登入可用。

## Capabilities

### New Capabilities

- `account-email-verification` — 定義本地註冊與登入的信箱驗證、已驗證 Google 帳號的行為，以及 ChessOracle 帳號驗證郵件。
- `resend-email-delivery` — 定義應用程式經 Django 以 Resend HTTP API 寄信及回報失敗的行為。

### Modified Capabilities

## Impact

- 設定與寄信後端位於 config/settings/base.py、apps/accounts/email_backend.py 及 .env.example。
- 驗證信和驗證碼頁使用 templates/account/email/ 與 templates/account/confirm_email_verification_code.html。
- 測試涵蓋本地帳號、Google OAuth 與 Resend 請求。沿用 django-allauth、requests 與現有 Resend 帳戶。
