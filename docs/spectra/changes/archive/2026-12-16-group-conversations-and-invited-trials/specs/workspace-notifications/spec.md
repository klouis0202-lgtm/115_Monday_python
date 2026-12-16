## ADDED Requirements

### Requirement: New group chat messages appear in workspace notifications

A committed message SHALL create or update an unread workspace notification for each other current member of its group, including the administrator. Notifications for an existing unread conversation SHALL be grouped by recipient and group and link to the group chat. The workspace SHALL update the unread indication while the page is visible. Acknowledging a displayed chat notification SHALL cover only messages represented by the version displayed. Removed members SHALL receive no new notifications and SHALL no longer see chat notifications for that group.

#### Scenario: Several messages from the same group produce one unread entry

- **WHEN** a member receives several new messages in one group and a message in another group
- **THEN** the workspace shows its unread indication and one chat entry per group
- **AND** selecting an entry opens that group's chat and the sender receives no notification for their own message

#### Scenario: A chat notification updates before acknowledgement

- **GIVEN** a member opens the notification panel and sees a chat entry
- **WHEN** a newer message updates that same entry before the member selects the displayed version
- **THEN** the newer message still causes an unread indication

### Requirement: Workspace notifications expire after five days

The system SHALL retain each workspace notification for five days from its latest notification timestamp. For a grouped unread chat, this timestamp SHALL be the latest message included in that notification. Reading a notification SHALL NOT reset its retention period. Expired notifications SHALL be omitted from workspace results, the unread indicator and read updates at the expiration boundary. Scheduled work SHALL delete expired notification records, regardless of read status, without deleting related application, chat or trial records.

#### Scenario: Both unread and read notifications expire

- **GIVEN** a read and an unread notification both have a latest notification timestamp of Monday 09:00
- **WHEN** the same clock reaches Saturday 09:00
- **THEN** neither notification appears or contributes to the unread indicator
- **AND** a scheduled cleanup deletes both records while their related records are preserved

#### Scenario: Grouped chat receives another message before expiration

- **GIVEN** an unread grouped chat notification was created on Monday and receives another message on Wednesday
- **WHEN** the cleanup checks it five days after Monday's message
- **THEN** that notification remains visible and is scheduled to expire five days after Wednesday's message

## MODIFIED Requirements

### Requirement: Workspace notifications show unread status

The workspace home SHALL offer an upper-right notification control. The control SHALL show a white dot and an accessible unread indication when the signed-in account has unexpired unread notifications. Opening the panel SHALL leave the unread state unchanged. Selecting an individual notification SHALL mark only the selected notification and its displayed version as read. Read notifications SHALL appear gray with readable contrast. Notifications linked to a destination SHALL retain normal navigation; notifications without a destination SHALL still provide an accessible control to mark them as read. Marking a notification as read SHALL NOT change application state.

#### Scenario: Opening the panel and selecting a notification have different effects

- **GIVEN** an account has two unread notifications
- **WHEN** the account opens the panel and selects one notification
- **THEN** opening the panel alone changes neither item, the selected item turns gray, and the other remains unread
- **AND** when the last unexpired unread notification is selected, the unread indication clears

#### Scenario: A notification without a destination can be marked read

- **WHEN** a user activates an unread notification with no available link using the keyboard
- **THEN** the item becomes read and appears gray without navigating away
- **AND** related applications retain their existing states

#### Scenario: A new notification arrives while reading

- **WHEN** a notification arrives after the panel loads but before the user selects an older notification
- **THEN** the new notification remains unread
