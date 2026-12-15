## Purpose

The workspace home alerts players to group applications and review outcomes.

## ADDED Requirements

### Requirement: Group events notify the intended recipient

A new pending group application SHALL create one notification for its group's administrator. Approval or rejection SHALL create one outcome notification for the applicant. Notifications SHALL be visible only to their recipients.

#### Scenario: New application notifies the administrator

- **WHEN** a player applies to join a group
- **THEN** the administrator receives one notification linking to the review area and other accounts cannot read it

#### Scenario: Review outcome notifies the applicant

- **WHEN** the administrator approves or rejects an application
- **THEN** the applicant receives one notification showing the corresponding outcome

### Requirement: Workspace notifications show unread status

The workspace home SHALL offer an upper-right notification control. The control SHALL show a white dot and an accessible unread indication when the signed-in account has unread notifications. Opening the panel SHALL mark only notifications successfully displayed to that account as read.

#### Scenario: Opening the panel clears the displayed unread notifications

- **WHEN** an account opens the panel and successfully views all of its unread notifications
- **THEN** the white dot clears and marking the notifications as read leaves any pending applications unchanged

#### Scenario: A new notification arrives while reading

- **WHEN** a notification arrives after the panel loads but before displayed notifications are marked as read
- **THEN** the new notification remains unread
