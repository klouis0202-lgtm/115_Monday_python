# email-first-local-accounts Specification

## Purpose

Email-first local accounts use verified email for new password sign-ins while preserving existing credentials and login options. Players recover eligible local accounts through a separate email code, and player-facing names stay independent of private registration identifiers.

## Requirements

### Requirement: Local signup with a private username

ChessOracle SHALL require an email address, a password, and matching password confirmation at local signup. The private username SHALL be optional. ChessOracle SHALL save the submitted private username when provided and the complete stored registration email as the private username when the field is blank.

#### Scenario: Omitted private username

- **WHEN** a player registers with valid local credentials and an empty username
- **THEN** ChessOracle stores the complete registration email as the private username and begins the existing email verification flow

##### Example: Default preserves the domain

- **GIVEN** a registration email stored as `rook@example.com`
- **WHEN** signup succeeds with the username field empty
- **THEN** the account's private username is `rook@example.com`

#### Scenario: Supplied private username

- **WHEN** a player registers with valid local credentials and supplies a username
- **THEN** ChessOracle stores that username as private account data and begins the existing email verification flow

##### Example: Explicit username takes precedence

- **GIVEN** a registration email of `rook@example.com`
- **WHEN** signup succeeds with `quietrook` entered in the username field
- **THEN** the account's private username is `quietrook`

#### Scenario: Missing required registration information

- **WHEN** a player submits a registration without an email address, without either password field, or with mismatched passwords
- **THEN** ChessOracle reports the field error without creating the account or sending a verification code


<!-- @trace
source: email-first-local-accounts
updated: 2026-12-06
code:
  - apps/chess/templates/chess/room_list.html
  - templates/account/email/email_confirmation_signup_message.html
  - templates/account/email/email_confirmation_message.html
  - apps/accounts/social_adapter.py
  - templates/account/email/email_confirmation_signup_message.txt
  - apps/accounts/email_backend.py
  - apps/accounts/migrations/0003_legacy_username_cutover.py
  - apps/accounts/legacy_login.py
  - apps/accounts/migrations/0002_account_identifiers.py
  - templates/account/email/email_confirmation_signup_subject.txt
  - apps/accounts/middleware.py
  - apps/accounts/models.py
  - apps/chess/views.py
  - test_email_text.py
  - templates/account/login.html
  - apps/chess/tests.py
  - .env.example
  - apps/accounts/display_names.py
  - apps/accounts/password_recovery.py
  - test_email_otp.py
  - templates/account/verification_email_unavailable.html
  - apps/accounts/urls.py
  - apps/accounts/signup.py
  - apps/accounts/tests.py
  - templates/account/confirm_password_reset_code.html
  - templates/socialaccount/authentication_error.html
  - templates/account/confirm_email_verification_code.html
  - apps/chess/room_cache.py
  - templates/account/email/verification_body.html
  - apps/chess/templates/chess/room_detail.html
  - templates/account/email/verification_body.txt
  - config/urls.py
  - templates/account/email/email_confirmation_message.txt
  - templates/account/password_reset.html
  - config/settings/base.py
  - templates/account/email/email_confirmation_subject.txt
tests:
  - apps/accounts/test_resend_signup.py
  - apps/accounts/test_account_migration.py
  - apps/accounts/test_local_login.py
  - apps/chess/test_player_name_privacy.py
  - apps/accounts/test_email_verification.py
  - apps/accounts/test_password_recovery.py
  - apps/accounts/test_email_templates.py
  - apps/accounts/test_email_backend.py
  - apps/accounts/test_local_signup.py
-->

---
### Requirement: Registration password constraints

ChessOracle SHALL validate new local registration passwords on the server. The password SHALL contain 8 through 16 characters inclusive, at least one English letter, and at least one digit. Existing password safety checks SHALL continue to apply.

#### Scenario: Direct registration submission

- **WHEN** a player submits a matching password pair directly to the registration endpoint
- **THEN** ChessOracle applies the length and composition requirements before creating an account or sending a code

##### Example: Length and composition boundaries

Each otherwise valid submission is assessed as follows.

| Password input | Expected outcome |
| --- | --- |
| A 7-character password containing an English letter and digit | Field error |
| An 8-character or 16-character password with an English letter and digit that passes existing checks | Password validation passes |
| A 17-character password containing an English letter and digit | Field error |
| An 8-character password containing letters but no digit | Field error |
| An 8-character password containing digits but no English letter | Field error |


<!-- @trace
source: email-first-local-accounts
updated: 2026-12-06
code:
  - apps/chess/templates/chess/room_list.html
  - templates/account/email/email_confirmation_signup_message.html
  - templates/account/email/email_confirmation_message.html
  - apps/accounts/social_adapter.py
  - templates/account/email/email_confirmation_signup_message.txt
  - apps/accounts/email_backend.py
  - apps/accounts/migrations/0003_legacy_username_cutover.py
  - apps/accounts/legacy_login.py
  - apps/accounts/migrations/0002_account_identifiers.py
  - templates/account/email/email_confirmation_signup_subject.txt
  - apps/accounts/middleware.py
  - apps/accounts/models.py
  - apps/chess/views.py
  - test_email_text.py
  - templates/account/login.html
  - apps/chess/tests.py
  - .env.example
  - apps/accounts/display_names.py
  - apps/accounts/password_recovery.py
  - test_email_otp.py
  - templates/account/verification_email_unavailable.html
  - apps/accounts/urls.py
  - apps/accounts/signup.py
  - apps/accounts/tests.py
  - templates/account/confirm_password_reset_code.html
  - templates/socialaccount/authentication_error.html
  - templates/account/confirm_email_verification_code.html
  - apps/chess/room_cache.py
  - templates/account/email/verification_body.html
  - apps/chess/templates/chess/room_detail.html
  - templates/account/email/verification_body.txt
  - config/urls.py
  - templates/account/email/email_confirmation_message.txt
  - templates/account/password_reset.html
  - config/settings/base.py
  - templates/account/email/email_confirmation_subject.txt
tests:
  - apps/accounts/test_resend_signup.py
  - apps/accounts/test_account_migration.py
  - apps/accounts/test_local_login.py
  - apps/chess/test_player_name_privacy.py
  - apps/accounts/test_email_verification.py
  - apps/accounts/test_password_recovery.py
  - apps/accounts/test_email_templates.py
  - apps/accounts/test_email_backend.py
  - apps/accounts/test_local_signup.py
-->

---
### Requirement: Email sign-in and legacy access

The main local sign-in form SHALL accept email and password. ChessOracle SHALL offer a separate username and password sign-in path restricted to accounts present at the rollout cutover. Existing accounts SHALL retain their previously available sign-in methods, current passwords, and verification state. Local sign-in SHALL verify the existing password without applying the new registration password constraints.

#### Scenario: Verified new account signs in with email

- **WHEN** a new local account submits its verified email and correct password in the main sign-in form
- **THEN** ChessOracle starts an authenticated session

#### Scenario: New account attempts username sign-in

- **WHEN** a new local account submits its private username or generated Django username as a username credential, including by directly submitting the legacy form
- **THEN** ChessOracle rejects the attempt without starting a session or sending a verification code
- **AND** an identifier equal to the registration email remains usable through the email sign-in form as an email credential

#### Scenario: Verified legacy account retains its prior credentials

- **WHEN** a verified legacy account submits a previously accepted email or username through the corresponding form and its correct existing password, including a password outside the new registration rules
- **THEN** ChessOracle starts an authenticated session and leaves the stored password unchanged

#### Scenario: Legacy username resembles another account's email

- **WHEN** a legacy username matches the text of another account's email address
- **THEN** ChessOracle resolves the legacy form submission by username and the main form submission by email

##### Example: The same input identifies different accounts

- **GIVEN** a legacy account with the username `rook@example.com` and a different account with the verified email `rook@example.com`
- **WHEN** each player submits `rook@example.com` with their own correct password in the corresponding form
- **THEN** the legacy form signs in the first player and the email form signs in the second


<!-- @trace
source: email-first-local-accounts
updated: 2026-12-06
code:
  - apps/chess/templates/chess/room_list.html
  - templates/account/email/email_confirmation_signup_message.html
  - templates/account/email/email_confirmation_message.html
  - apps/accounts/social_adapter.py
  - templates/account/email/email_confirmation_signup_message.txt
  - apps/accounts/email_backend.py
  - apps/accounts/migrations/0003_legacy_username_cutover.py
  - apps/accounts/legacy_login.py
  - apps/accounts/migrations/0002_account_identifiers.py
  - templates/account/email/email_confirmation_signup_subject.txt
  - apps/accounts/middleware.py
  - apps/accounts/models.py
  - apps/chess/views.py
  - test_email_text.py
  - templates/account/login.html
  - apps/chess/tests.py
  - .env.example
  - apps/accounts/display_names.py
  - apps/accounts/password_recovery.py
  - test_email_otp.py
  - templates/account/verification_email_unavailable.html
  - apps/accounts/urls.py
  - apps/accounts/signup.py
  - apps/accounts/tests.py
  - templates/account/confirm_password_reset_code.html
  - templates/socialaccount/authentication_error.html
  - templates/account/confirm_email_verification_code.html
  - apps/chess/room_cache.py
  - templates/account/email/verification_body.html
  - apps/chess/templates/chess/room_detail.html
  - templates/account/email/verification_body.txt
  - config/urls.py
  - templates/account/email/email_confirmation_message.txt
  - templates/account/password_reset.html
  - config/settings/base.py
  - templates/account/email/email_confirmation_subject.txt
tests:
  - apps/accounts/test_resend_signup.py
  - apps/accounts/test_account_migration.py
  - apps/accounts/test_local_login.py
  - apps/chess/test_player_name_privacy.py
  - apps/accounts/test_email_verification.py
  - apps/accounts/test_password_recovery.py
  - apps/accounts/test_email_templates.py
  - apps/accounts/test_email_backend.py
  - apps/accounts/test_local_signup.py
-->

---
### Requirement: Player name privacy

ChessOracle SHALL keep private signup usernames separate from player-facing display names. Room pages and room-list response data SHALL use a display name or a safe fallback and SHALL NOT expose a full email address or derive displayed names from a private signup username.

#### Scenario: Room owner did not supply a private username

- **WHEN** a new local account whose private username equals its full email creates a room without supplying a public name
- **THEN** the room's creator label and room-list owner name display a neutral player name without the email

##### Example: Room data uses the display name

- **GIVEN** a player's private username is `rook@example.com` and the player's generated display name is `Player 217`
- **WHEN** the player opens their room and loads their room list
- **THEN** the creator label and `owner_name` show `Player 217`

#### Scenario: Legacy display fallback resembles an email

- **WHEN** the existing fallback for a room owner would expose a full email address as the displayed name
- **THEN** ChessOracle supplies a neutral player name in the page and the room-list response


<!-- @trace
source: fix-display-name-and-computer-analysis
updated: 2026-12-06
code:
  - staticfiles/chess/css/game_review.css
  - templates/account/display_name.html
  - apps/accounts/signup.py
  - apps/chess/review_views.py
  - apps/chess/gameplay.py
  - staticfiles/chess/js/game_detail.js.gz
  - apps/chess/templates/chess/partials/game_review.html
  - apps/accounts/display_names.py
  - apps/accounts/urls.py
  - staticfiles/chess/css/game_review.d48dcef8dd99.css.gz
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/templates/chess/room_list.html
  - apps/accounts/views.py
  - apps/chess/tasks.py
  - README.md
  - apps/chess/views.py
  - staticfiles/chess/js/game_review.a32ccea60a80.js.gz
  - apps/chess/review.py
  - staticfiles/chess/js/game_review.js
  - staticfiles/chess/js/game_review.js.gz
  - apps/chess/static/chess/js/game_detail.js
  - staticfiles/chess/js/game_review.a32ccea60a80.js
  - test_email_otp.py
  - config/celery.py
  - apps/chess/templates/chess/game_detail.html
  - apps/accounts/forms.py
  - apps/chess/static/chess/js/game_review.js
  - staticfiles/chess/css/game_review.css.gz
  - staticfiles/chess/css/game_review.d48dcef8dd99.css
  - staticfiles/chess/js/game_detail.b16b981da481.js
  - test_email_text.py
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/game_detail.js
  - staticfiles/chess/js/game_detail.b16b981da481.js.gz
tests:
  - apps/core/test_celery_bootstrap.py
  - apps/chess/test_computer_moves.py
  - apps/chess/test_review.py
  - apps/chess/test_review_views.py
  - apps/accounts/test_local_signup.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_review_worker.py
  - apps/chess/test_player_name_privacy.py
  - apps/chess/test_review_page.py
  - apps/chess/test_analysis.py
-->

---
### Requirement: Existing verification and Google sign-in

ChessOracle SHALL preserve mandatory allauth email code verification and its delivery, expiry, retry, and resend behavior. ChessOracle SHALL preserve Google sign-in, eligible automatic signup, and eligible account linking.

#### Scenario: Local sign-in requires verification

- **WHEN** a new account completes local signup or an unverified legacy account supplies valid local credentials
- **THEN** ChessOracle requires a valid email verification code before granting authenticated access

#### Scenario: Eligible verified Google sign-in

- **WHEN** an eligible Google callback returns a provider-verified email
- **THEN** ChessOracle continues the existing Google sign-in flow without requiring a local password or sending a local verification code


<!-- @trace
source: email-first-local-accounts
updated: 2026-12-06
code:
  - apps/chess/templates/chess/room_list.html
  - templates/account/email/email_confirmation_signup_message.html
  - templates/account/email/email_confirmation_message.html
  - apps/accounts/social_adapter.py
  - templates/account/email/email_confirmation_signup_message.txt
  - apps/accounts/email_backend.py
  - apps/accounts/migrations/0003_legacy_username_cutover.py
  - apps/accounts/legacy_login.py
  - apps/accounts/migrations/0002_account_identifiers.py
  - templates/account/email/email_confirmation_signup_subject.txt
  - apps/accounts/middleware.py
  - apps/accounts/models.py
  - apps/chess/views.py
  - test_email_text.py
  - templates/account/login.html
  - apps/chess/tests.py
  - .env.example
  - apps/accounts/display_names.py
  - apps/accounts/password_recovery.py
  - test_email_otp.py
  - templates/account/verification_email_unavailable.html
  - apps/accounts/urls.py
  - apps/accounts/signup.py
  - apps/accounts/tests.py
  - templates/account/confirm_password_reset_code.html
  - templates/socialaccount/authentication_error.html
  - templates/account/confirm_email_verification_code.html
  - apps/chess/room_cache.py
  - templates/account/email/verification_body.html
  - apps/chess/templates/chess/room_detail.html
  - templates/account/email/verification_body.txt
  - config/urls.py
  - templates/account/email/email_confirmation_message.txt
  - templates/account/password_reset.html
  - config/settings/base.py
  - templates/account/email/email_confirmation_subject.txt
tests:
  - apps/accounts/test_resend_signup.py
  - apps/accounts/test_account_migration.py
  - apps/accounts/test_local_login.py
  - apps/chess/test_player_name_privacy.py
  - apps/accounts/test_email_verification.py
  - apps/accounts/test_password_recovery.py
  - apps/accounts/test_email_templates.py
  - apps/accounts/test_email_backend.py
  - apps/accounts/test_local_signup.py
-->

---
### Requirement: Password recovery by email code

The existing forgot-password entry point SHALL accept an email address. ChessOracle SHALL send a one-time password reset code through the existing Resend backend only to the verified address of a single eligible account. For this proposal, eligibility requires an active account with a usable local password and an unambiguous verified email match. The response SHALL use the same status, next page, copy, and recovery controls for eligible, unknown, and ineligible addresses, including when initiating or repeating a send fails. Malformed email addresses and request limits SHALL be handled independently of account existence. A failed send SHALL grant no new reset authorization.

#### Scenario: Requesting a reset with or without an eligible account

- **WHEN** a visitor enters an eligible, unknown, inactive, unverified, ambiguous, or Google-only email address in the forgot-password form
- **THEN** the visitor sees the same code-entry page and a conditional message that a code is sent if the address is eligible
- **AND** only an eligible address is sent a reset code, with no account-existence notification sent to the other addresses

#### Scenario: Delivery fails

- **WHEN** Resend rejects or times out during an eligible reset request or resend
- **THEN** the visible outcome matches the response for an unknown email, including the option to request another code within the same request limits
- **AND** no new code is available for verification and any still-valid previously delivered code for the same reset remains usable


<!-- @trace
source: email-first-local-accounts
updated: 2026-12-06
code:
  - apps/chess/templates/chess/room_list.html
  - templates/account/email/email_confirmation_signup_message.html
  - templates/account/email/email_confirmation_message.html
  - apps/accounts/social_adapter.py
  - templates/account/email/email_confirmation_signup_message.txt
  - apps/accounts/email_backend.py
  - apps/accounts/migrations/0003_legacy_username_cutover.py
  - apps/accounts/legacy_login.py
  - apps/accounts/migrations/0002_account_identifiers.py
  - templates/account/email/email_confirmation_signup_subject.txt
  - apps/accounts/middleware.py
  - apps/accounts/models.py
  - apps/chess/views.py
  - test_email_text.py
  - templates/account/login.html
  - apps/chess/tests.py
  - .env.example
  - apps/accounts/display_names.py
  - apps/accounts/password_recovery.py
  - test_email_otp.py
  - templates/account/verification_email_unavailable.html
  - apps/accounts/urls.py
  - apps/accounts/signup.py
  - apps/accounts/tests.py
  - templates/account/confirm_password_reset_code.html
  - templates/socialaccount/authentication_error.html
  - templates/account/confirm_email_verification_code.html
  - apps/chess/room_cache.py
  - templates/account/email/verification_body.html
  - apps/chess/templates/chess/room_detail.html
  - templates/account/email/verification_body.txt
  - config/urls.py
  - templates/account/email/email_confirmation_message.txt
  - templates/account/password_reset.html
  - config/settings/base.py
  - templates/account/email/email_confirmation_subject.txt
tests:
  - apps/accounts/test_resend_signup.py
  - apps/accounts/test_account_migration.py
  - apps/accounts/test_local_login.py
  - apps/chess/test_player_name_privacy.py
  - apps/accounts/test_email_verification.py
  - apps/accounts/test_password_recovery.py
  - apps/accounts/test_email_templates.py
  - apps/accounts/test_email_backend.py
  - apps/accounts/test_local_signup.py
-->

---
### Requirement: Password reset code lifecycle

ChessOracle SHALL keep reset codes, emails, and pending reset state separate from registration email verification. A reset code SHALL be tied to the request session and the eligible account's email, expire after 180 seconds, and permit at most three incorrect attempts per issued code. Expiry or exhausted attempts SHALL end that code's verification and lead to a new request. The code-entry page SHALL offer a new-code request through the same rate-limited endpoint. A successfully sent replacement SHALL invalidate the earlier code in the same session and start a new validity period. A rate-limited request SHALL leave the current code intact.

#### Scenario: Replacing a reset code

- **WHEN** the visitor requests another code and the request is within the reset rate limits
- **THEN** ChessOracle sends a fresh code to the same eligible address, rejects the earlier code, and starts a new 180-second validity period

#### Scenario: Wrong, expired, or unmatched code

- **WHEN** the visitor submits an incorrect or expired reset code, presents a reset code in another session, or presents a registration code without a matching pending reset
- **THEN** ChessOracle does not authorize a password change and shows a generic error or restart prompt
- **AND** the third incorrect attempt ends the pending code verification


<!-- @trace
source: email-first-local-accounts
updated: 2026-12-06
code:
  - apps/chess/templates/chess/room_list.html
  - templates/account/email/email_confirmation_signup_message.html
  - templates/account/email/email_confirmation_message.html
  - apps/accounts/social_adapter.py
  - templates/account/email/email_confirmation_signup_message.txt
  - apps/accounts/email_backend.py
  - apps/accounts/migrations/0003_legacy_username_cutover.py
  - apps/accounts/legacy_login.py
  - apps/accounts/migrations/0002_account_identifiers.py
  - templates/account/email/email_confirmation_signup_subject.txt
  - apps/accounts/middleware.py
  - apps/accounts/models.py
  - apps/chess/views.py
  - test_email_text.py
  - templates/account/login.html
  - apps/chess/tests.py
  - .env.example
  - apps/accounts/display_names.py
  - apps/accounts/password_recovery.py
  - test_email_otp.py
  - templates/account/verification_email_unavailable.html
  - apps/accounts/urls.py
  - apps/accounts/signup.py
  - apps/accounts/tests.py
  - templates/account/confirm_password_reset_code.html
  - templates/socialaccount/authentication_error.html
  - templates/account/confirm_email_verification_code.html
  - apps/chess/room_cache.py
  - templates/account/email/verification_body.html
  - apps/chess/templates/chess/room_detail.html
  - templates/account/email/verification_body.txt
  - config/urls.py
  - templates/account/email/email_confirmation_message.txt
  - templates/account/password_reset.html
  - config/settings/base.py
  - templates/account/email/email_confirmation_subject.txt
tests:
  - apps/accounts/test_resend_signup.py
  - apps/accounts/test_account_migration.py
  - apps/accounts/test_local_login.py
  - apps/chess/test_player_name_privacy.py
  - apps/accounts/test_email_verification.py
  - apps/accounts/test_password_recovery.py
  - apps/accounts/test_email_templates.py
  - apps/accounts/test_email_backend.py
  - apps/accounts/test_local_signup.py
-->

---
### Requirement: Completing a password reset

ChessOracle SHALL accept a new password and confirmation only after a valid reset code is confirmed for that reset session. The verified reset authorization SHALL last at most 180 seconds from code confirmation and SHALL be consumed on successful password change. The same verified reset SHALL NOT authorize a second password change. ChessOracle SHALL apply the applicable server-side new-password validators and SHALL NOT complete registration email verification through this recovery flow.

#### Scenario: Completing the reset after code confirmation

- **WHEN** an eligible visitor confirms a valid code and submits matching new passwords that pass validation within the reset authorization period
- **THEN** ChessOracle changes the password, consumes the reset authorization, and makes the new password usable through the account's existing sign-in methods
- **AND** the previous password and the consumed reset authorization no longer work

#### Scenario: Direct or late password submission

- **WHEN** a visitor posts a new password without code confirmation, after the confirmation period expires, or after the verified reset is consumed
- **THEN** ChessOracle rejects the password change and allows the visitor to start a new reset request

<!-- @trace
source: email-first-local-accounts
updated: 2026-12-06
code:
  - apps/chess/templates/chess/room_list.html
  - templates/account/email/email_confirmation_signup_message.html
  - templates/account/email/email_confirmation_message.html
  - apps/accounts/social_adapter.py
  - templates/account/email/email_confirmation_signup_message.txt
  - apps/accounts/email_backend.py
  - apps/accounts/migrations/0003_legacy_username_cutover.py
  - apps/accounts/legacy_login.py
  - apps/accounts/migrations/0002_account_identifiers.py
  - templates/account/email/email_confirmation_signup_subject.txt
  - apps/accounts/middleware.py
  - apps/accounts/models.py
  - apps/chess/views.py
  - test_email_text.py
  - templates/account/login.html
  - apps/chess/tests.py
  - .env.example
  - apps/accounts/display_names.py
  - apps/accounts/password_recovery.py
  - test_email_otp.py
  - templates/account/verification_email_unavailable.html
  - apps/accounts/urls.py
  - apps/accounts/signup.py
  - apps/accounts/tests.py
  - templates/account/confirm_password_reset_code.html
  - templates/socialaccount/authentication_error.html
  - templates/account/confirm_email_verification_code.html
  - apps/chess/room_cache.py
  - templates/account/email/verification_body.html
  - apps/chess/templates/chess/room_detail.html
  - templates/account/email/verification_body.txt
  - config/urls.py
  - templates/account/email/email_confirmation_message.txt
  - templates/account/password_reset.html
  - config/settings/base.py
  - templates/account/email/email_confirmation_subject.txt
tests:
  - apps/accounts/test_resend_signup.py
  - apps/accounts/test_account_migration.py
  - apps/accounts/test_local_login.py
  - apps/chess/test_player_name_privacy.py
  - apps/accounts/test_email_verification.py
  - apps/accounts/test_password_recovery.py
  - apps/accounts/test_email_templates.py
  - apps/accounts/test_email_backend.py
  - apps/accounts/test_local_signup.py
-->

---
### Requirement: Local account owners can set a public display name

ChessOracle SHALL accept an optional public display name at local signup and SHALL let an authenticated local account owner update their own public display name. It SHALL trim surrounding whitespace, apply the profile field's length limit, and reject a nonblank name that contains a full email address or equals the private username without regard to case. If the public display name is blank, ChessOracle SHALL use the neutral player label. A successful public name update SHALL be reflected by subsequent room pages and room-list responses, including previously cached listings.

#### Scenario: A verified new account displays the submitted name

- **GIVEN** a player submits ` 小棋 ` as the public display name and completes email verification
- **WHEN** the player signs in and opens their room list and room
- **THEN** the greeting, room creator label, and room-list `owner_name` show `小棋`

#### Scenario: An existing account changes its neutral label

- **GIVEN** a signed-in owner has a generated display name and a cached room list
- **WHEN** the owner saves `小棋` using the room-list name settings
- **THEN** the owner sees `小棋` in the greeting, creator label, and next room-list response

#### Scenario: A submitted name would expose private data

- **WHEN** a local signup or authenticated name update submits a public name that contains a full email address or equals the private username without regard to case
- **THEN** the form identifies the public-name error and does not save it

##### Example: Private identifier checks

| Private username | Submitted public name | Expected result |
| --- | --- | --- |
| `quietrook` | `QuietRook` | Public-name error |
| `quietrook` | `Rook <rook@example.com>` | Public-name error |
| `quietrook` | `小棋` | Name accepted |

#### Scenario: An unauthenticated visitor attempts to change a name

- **WHEN** a visitor without a signed-in account submits a name update
- **THEN** ChessOracle requires authentication and no account name changes

<!-- @trace
source: fix-display-name-and-computer-analysis
updated: 2026-12-06
code:
  - staticfiles/chess/css/game_review.css
  - templates/account/display_name.html
  - apps/accounts/signup.py
  - apps/chess/review_views.py
  - apps/chess/gameplay.py
  - staticfiles/chess/js/game_detail.js.gz
  - apps/chess/templates/chess/partials/game_review.html
  - apps/accounts/display_names.py
  - apps/accounts/urls.py
  - staticfiles/chess/css/game_review.d48dcef8dd99.css.gz
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/templates/chess/room_list.html
  - apps/accounts/views.py
  - apps/chess/tasks.py
  - README.md
  - apps/chess/views.py
  - staticfiles/chess/js/game_review.a32ccea60a80.js.gz
  - apps/chess/review.py
  - staticfiles/chess/js/game_review.js
  - staticfiles/chess/js/game_review.js.gz
  - apps/chess/static/chess/js/game_detail.js
  - staticfiles/chess/js/game_review.a32ccea60a80.js
  - test_email_otp.py
  - config/celery.py
  - apps/chess/templates/chess/game_detail.html
  - apps/accounts/forms.py
  - apps/chess/static/chess/js/game_review.js
  - staticfiles/chess/css/game_review.css.gz
  - staticfiles/chess/css/game_review.d48dcef8dd99.css
  - staticfiles/chess/js/game_detail.b16b981da481.js
  - test_email_text.py
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/game_detail.js
  - staticfiles/chess/js/game_detail.b16b981da481.js.gz
tests:
  - apps/core/test_celery_bootstrap.py
  - apps/chess/test_computer_moves.py
  - apps/chess/test_review.py
  - apps/chess/test_review_views.py
  - apps/accounts/test_local_signup.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_review_worker.py
  - apps/chess/test_player_name_privacy.py
  - apps/chess/test_review_page.py
  - apps/chess/test_analysis.py
-->