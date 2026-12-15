## MODIFIED Requirements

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
