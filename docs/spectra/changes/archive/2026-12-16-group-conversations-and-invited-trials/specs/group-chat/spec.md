## Purpose

Give group members a private conversation on the group home page. Members can exchange text and images and catch up on earlier messages.

## ADDED Requirements

### Requirement: Current group members exchange chat messages and images

The group home page SHALL provide a chat area for the administrator and approved members. Chat SHALL show the author's public display name, timestamp, text and any attached image. A member SHALL be able to send plain text, one supported image, or both, retrieve earlier messages, and see newly committed messages while the chat is open. All chat reads, writes and image requests SHALL require current membership in the message's group.

#### Scenario: A second member sees a new message and its image

- **GIVEN** two approved members have opened the same group's chat
- **WHEN** one sends a message with a valid image
- **THEN** both can see the message and image without reloading the group page
- **AND** the message is available in the group's conversation history

#### Scenario: Outsiders and removed members cannot open old chat links

- **WHEN** an account with no current membership requests chat data, sends a message or opens an existing attachment URL
- **THEN** the request returns 404 without disclosing chat content or saving a message

#### Scenario: A failed or retried submission preserves history

- **WHEN** a member sends an empty message or an invalid, oversized or unsupported image
- **THEN** the chat reports the validation failure and no message or notification is created
- **AND** retrying an already accepted submission with the same request identifier produces one visible message
