# account-email-verification Specification

## Purpose

Account email verification proves control of a mailbox before local password access and presents a consistent ChessOracle experience.

## Requirements

### Requirement: Verify email before local password access

ChessOracle SHALL require an allauth email verification code before a new local account or an existing unverified local account gains authenticated access. The code SHALL consist of six digits and expire after 600 seconds. Each verification flow SHALL enforce a maximum of three incorrect attempts and two user-requested resends under the configured allauth limits.

#### Scenario: Successful local signup

- **WHEN** a user submits valid local registration details
- **THEN** ChessOracle sends a verification code and shows the code entry page without granting authenticated access
- **AND** submitting the current valid code verifies the mailbox and completes the pending sign-in

#### Scenario: Existing account requires verification

- **WHEN** an existing account with an unverified mailbox signs in with a correct local password
- **THEN** ChessOracle requires the mailbox verification flow before granting access

#### Scenario: Incorrect or expired code

- **WHEN** an unverified user submits an incorrect or expired code
- **THEN** the flow does not verify the mailbox or grant authenticated access and explains the permitted next step
- **AND** a third incorrect attempt prevents further attempts in that verification flow

#### Scenario: Resend limit

- **WHEN** a user requests a resend and the configured rate and resend limits allow it
- **THEN** ChessOracle issues a fresh code
- **AND** a request after the two permitted resends issues no additional email in the same flow

#### Scenario: Verification delivery fails

- **WHEN** the application cannot send a registration, login verification, or resend email
- **THEN** the user receives a retryable failure message and the mailbox remains unverified

#### Scenario: Sign in with an already verified address

- **WHEN** an already verified local user supplies valid credentials or an eligible Google login returns a provider-verified email
- **THEN** ChessOracle completes the normal sign-in without sending a local signup code


<!-- @trace
source: resend-signup-email-verification
updated: 2026-12-06
code:
  - apps/accounts/middleware.py
  - config/settings/base.py
  - templates/account/email/email_confirmation_message.html
  - test_email_text.py
  - templates/account/email/email_confirmation_signup_subject.txt
  - templates/account/email/verification_body.html
  - templates/account/email/email_confirmation_message.txt
  - .env.example
  - templates/account/email/email_confirmation_signup_message.txt
  - templates/account/email/verification_body.txt
  - templates/account/verification_email_unavailable.html
  - test_email_otp.py
  - templates/account/confirm_email_verification_code.html
  - templates/account/email/email_confirmation_subject.txt
  - templates/account/email/email_confirmation_signup_message.html
  - apps/accounts/email_backend.py
tests:
  - apps/accounts/test_email_backend.py
  - apps/accounts/test_email_verification.py
  - apps/accounts/test_resend_signup.py
  - apps/accounts/test_email_templates.py
-->

---
### Requirement: ChessOracle verification messages and page

ChessOracle SHALL provide Traditional Chinese verification email subjects, HTML and plain-text bodies, and a branded code entry page using the shared account layout. Verification email subjects SHALL display the ChessOracle brand once, independent of the Django Site configuration. Both message bodies SHALL include the same code, its validity period, and instructions to enter it in the browser when code verification is used. The subject and code message bodies SHALL NOT display a local Site address. If link verification is enabled and initiated from the public HTTPS site, both message bodies SHALL contain the same public HTTPS confirmation link.

#### Scenario: Verification message renders both formats

- **GIVEN** the configured Django Site name and domain are `127.0.0.1:8000`
- **WHEN** allauth renders the initial signup email or a subsequent verification email
- **THEN** the resulting Traditional Chinese subject contains the ChessOracle brand once
- **AND** the HTML and plain-text bodies contain the same code, expiry, and browser-entry instructions
- **AND** neither the subject nor either body contains the local Site address

#### Scenario: Link verification uses the public HTTPS site

- **GIVEN** link verification is enabled and the Django Site domain is a loopback address
- **WHEN** verification is initiated from the public HTTPS site
- **THEN** the plain-text and HTML bodies contain the same public HTTPS confirmation URL with the confirmation route and token

#### Scenario: Verification page provides recovery

- **WHEN** a user opens the pending code entry page
- **THEN** the page shows a labeled code field, any form errors, and the resend action when allauth permits it

<!-- @trace
source: brand-account-emails
updated: 2026-12-15
code:
  - config/settings/base.py
  - templates/account/email/base_message.txt
  - templates/account/email/email_confirmation_signup_subject.txt
  - templates/account/email/email_confirmation_subject.txt
tests:
  - apps/accounts/test_email_templates.py
  - apps/accounts/test_password_recovery.py
  - apps/accounts/test_resend_signup.py
-->