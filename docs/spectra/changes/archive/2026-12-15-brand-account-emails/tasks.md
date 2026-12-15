## 1. 帳號郵件呈現

- [x] 1.1 固定帳號郵件主旨前綴，完成 ChessOracle verification messages and page 的主旨修正。設定共用 ChessOracle 前綴，調整兩份驗證主旨模板，讓原有繁中主旨只顯示一次品牌。更新 `apps/accounts/test_email_templates.py` 以實際共用設定驗證完整主旨和兩種格式，並在 `apps/accounts/test_resend_signup.py` 的模擬送信測試以本機 Site 驗證主旨、正文、HTML 與同一驗證碼。
- [x] 1.2 共用純文字郵件品牌，完成 Password recovery by email code 的呈現修正。讓繼承共用模板的帳號郵件顯示 ChessOracle 問候與署名，保留用途內文，省略本機網域。擴充 `apps/accounts/test_password_recovery.py` 的適格帳號測試，以本機 Site 驗證主旨、品牌、重設碼、輸入說明及本機位址缺席。

## 2. 公開連結與回歸驗證

- [x] 2.1 [after: 1.1] 驗證公開 HTTPS 驗證連結。在 `apps/accounts/test_email_templates.py` 讓連結測試使用公開 HTTPS 請求及本機 Site，從 allauth 產生確認連結，並驗證純文字與 HTML 皆含預期的公開來源、確認路徑與權杖。
- [x] 2.2 [after: 1.2, 2.1] 執行帳號郵件回歸測試，確認寄送及驗證流程通過。以 `python manage.py test apps.accounts.test_email_templates apps.accounts.test_resend_signup apps.accounts.test_password_recovery apps.accounts.test_email_verification` 驗證，不對外寄信。
