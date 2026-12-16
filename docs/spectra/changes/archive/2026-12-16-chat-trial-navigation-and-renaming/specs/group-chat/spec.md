## ADDED Requirements

### Requirement: Members can expand group chat without losing their place

Group chat SHALL offer an expanded dialog that uses the same conversation and composer as the group page. Opening or closing the dialog SHALL preserve the loaded history, scroll position, draft text, selected attachment, and submission state.

#### Scenario: A member expands and closes a chat in progress

- **WHEN** a member has loaded older messages, entered a draft, selected an attachment, and activates Expand
- **THEN** the expanded chat SHALL retain the draft, attachment, history and scroll position, and continue receiving messages
- **WHEN** the member closes the dialog with the close button or Escape
- **THEN** the inline chat SHALL retain that state and focus SHALL return to Expand

### Requirement: Current group members can see chat author avatars

The chat SHALL display the author's profile avatar beside the display name when the requester and author are current members of the message's group and the image is available. The list and successful send responses SHALL provide a nullable same-site avatar URL scoped to the group and message. The avatar response SHALL be private and non-storable.

#### Scenario: An eligible author sends a message with a profile avatar

- **WHEN** a current member loads the message or receives it in a successful send response and the author's avatar is available
- **THEN** the chat SHALL show that avatar in both inline and expanded views

#### Scenario: An avatar is unavailable or access has ended

- **WHEN** the author has no available avatar, the author leaves the group, or the image fails to load
- **THEN** the chat SHALL show the default avatar
- **WHEN** an outsider or removed member requests the image, the author is no longer a member, or the message belongs to another group
- **THEN** the endpoint SHALL deny access to the image
