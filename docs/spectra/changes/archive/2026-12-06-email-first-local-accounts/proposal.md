## Why

ChessOracle 目前用信箱註冊，登入卻同時接受信箱及使用者名稱。新本地帳號需要明確以信箱辨識，同時保留既有帳號可用的登入方式與現有密碼。

## What Changes

- 本地註冊要求電子信箱、密碼及確認密碼。使用者名稱選填，留空時私下保存與註冊信箱相同的值。
- 新本地帳號只能以信箱進行密碼登入。舊帳號沿用可用的信箱與使用者名稱登入，建議把使用者名稱登入放在獨立入口。
- 公開顯示名稱與私有使用者名稱分離。房間頁與房間清單資料不得以完整信箱作為玩家名稱。
- 註冊密碼為 8～16 字元，建議將英數混合定義為至少一個英文字母及一個數字。其他字元與日後設定新密碼的適用範圍列於設計，待審閱。
- 延續 allauth 強制信箱驗證、Resend 寄送及原有驗證碼限制。Google 登入、符合條件的自動註冊及帳號連結依現行流程運作。

## Capabilities

### New Capabilities

- `email-first-local-accounts` 涵蓋新本地帳號的註冊、登入、舊帳號相容性與玩家名稱隱私。

### Modified Capabilities

## Impact

- 本地註冊與登入會涉及 apps/accounts/、config/settings/base.py、config/urls.py、templates/account/signup.html 及 templates/account/login.html。
- 玩家名稱會涉及 apps/chess/views.py 及 apps/chess/templates/chess/ 的房間頁面。帳號資格與私有名稱會涉及資料遷移。
- 目前未封存的 resend-signup-email-verification 變更提供信箱驗證的行為基準。應保留該變更的驗證流程，並在兩項變更共有的設定與測試檔中整合。
