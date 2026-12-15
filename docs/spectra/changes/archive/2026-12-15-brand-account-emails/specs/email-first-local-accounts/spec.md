## MODIFIED Requirements

### Requirement: Password recovery by email code

The existing forgot-password entry point SHALL accept an email address. ChessOracle SHALL send a one-time password reset code through the existing Resend backend only to the verified address of a single eligible account. For this proposal, eligibility requires an active account with a usable local password and an unambiguous verified email match. The response SHALL use the same status, next page, copy, and recovery controls for eligible, unknown, and ineligible addresses, including when initiating or repeating a send fails. Malformed email addresses and request limits SHALL be handled independently of account existence. A failed send SHALL grant no new reset authorization. The reset code email subject and body SHALL show ChessOracle branding independently of the Django Site configuration and SHALL NOT expose a local Site address. The email SHALL contain the reset code and instructions to enter it in the browser.

#### Scenario: Requesting a reset with or without an eligible account

- **WHEN** a visitor enters an eligible, unknown, inactive, unverified, ambiguous, or Google-only email address in the forgot-password form
- **THEN** the visitor sees the same code-entry page and a conditional message that a code is sent if the address is eligible
- **AND** only an eligible address is sent a reset code, with no account-existence notification sent to the other addresses

#### Scenario: Delivery fails

- **WHEN** Resend rejects or times out during an eligible reset request or resend
- **THEN** the visible outcome matches the response for an unknown email, including the option to request another code within the same request limits
- **AND** no new code is available for verification and any still-valid previously delivered code for the same reset remains usable

#### Scenario: Reset email presents the ChessOracle brand

- **GIVEN** the configured Django Site name and domain are `127.0.0.1:8000`
- **WHEN** an eligible account receives a password reset code
- **THEN** the subject and body show the ChessOracle brand and omit the local Site address
- **AND** the body contains the issued code and instructs the recipient to enter it in the browser
