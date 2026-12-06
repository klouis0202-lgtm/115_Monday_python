## Purpose

Resend email delivery gives every Django mail caller a consistent HTTP transport and observable delivery submission results.

## ADDED Requirements

### Requirement: Route Django mail through Resend HTTP API

The deployed application SHALL send outgoing Django email through the Resend send-email endpoint, taking credentials and the default sender from the configured environment. The backend SHALL preserve the Django message envelope and supported bodies.

#### Scenario: Send a multipart account email

- **WHEN** allauth sends a Django email with a plain-text body and an HTML alternative
- **THEN** the application posts one request to Resend with the configured ChessOracle sender, recipient, subject, and both bodies
- **AND** the backend counts the message only after a successful response containing a message identifier

#### Scenario: Preserve message fields

- **WHEN** another Django caller sends a message with CC, BCC or Reply-To
- **THEN** the backend maps the supplied fields to Resend without merging BCC into visible recipients

### Requirement: Report delivery submission failures

The backend SHALL apply a bounded request timeout and report HTTP rejections, network failures, and responses missing a message identifier according to Django's fail_silently contract. Diagnostic logs SHALL exclude API credentials, message bodies, and verification codes.

#### Scenario: Resend rejects the request

- **WHEN** Resend rejects a message or the request times out
- **THEN** the message is excluded from the sent count and the backend raises a delivery error when fail_silently is false

#### Scenario: Caller requests silent failures

- **WHEN** a request fails and the Django caller uses fail_silently
- **THEN** the backend excludes the failed message from the sent count and returns without raising that delivery error
