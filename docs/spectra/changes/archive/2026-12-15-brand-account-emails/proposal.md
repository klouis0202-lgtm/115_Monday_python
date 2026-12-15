## Problem

當 Django Site 以 `127.0.0.1:8000` 作為站名或網域時，提交本地帳號註冊後收到的驗證信可能顯示 `[127.0.0.1:8000] ChessOracle｜驗證你的註冊信箱`。符合資格的帳號申請重設密碼時，預設郵件也會在問候語和頁尾顯示該位址。

## Root Cause

allauth 預設使用 Django Site 的名稱產生主旨前綴，並在共用純文字模板中顯示站名和網域。本機資料庫的站名與網域均為 `127.0.0.1:8000`。註冊驗證信的自訂內文已寫入 ChessOracle 品牌，但自訂主旨仍經過 allauth 的預設前綴邏輯。

## Proposed Solution

由帳號郵件設定提供固定的 ChessOracle 主旨前綴，由郵件模板提供品牌問候語和署名。移除共用帳號信件頁尾中僅供展示的站台位址，並驗證啟用連結式信箱驗證時，透過公開 HTTPS 網址發起的請求可產生可用連結。

## Success Criteria

- 註冊與後續信箱驗證的郵件測試在 Site 使用 `127.0.0.1:8000` 時，確認主旨僅有一個 ChessOracle 品牌，且純文字與 HTML 都保留同一驗證碼與使用說明。
- 密碼重設的郵件測試以同一 Site 驗證主旨與內文顯示 ChessOracle，且收件者可取得重設碼和輸入說明，信件不顯示本機位址。
- 連結式信箱驗證測試以公開 HTTPS 請求和本機 Site 並存的情境，確認純文字與 HTML 都使用同一可用的公開確認連結。

## Impact

- Affected specs: account-email-verification, email-first-local-accounts
- Affected code:
  - Modified: config/settings/base.py, templates/account/email/email_confirmation_signup_subject.txt, templates/account/email/email_confirmation_subject.txt, apps/accounts/test_email_templates.py, apps/accounts/test_resend_signup.py, apps/accounts/test_password_recovery.py
  - New: templates/account/email/base_message.txt
