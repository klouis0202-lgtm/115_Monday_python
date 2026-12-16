# workspace-notifications Specification

## Purpose

The workspace home alerts players to group applications and review outcomes.

## Requirements

### Requirement: Group events notify the intended recipient

A new pending group application SHALL create one notification for its group's administrator. Approval or rejection SHALL create one outcome notification for the applicant. Notifications SHALL be visible only to their recipients.

#### Scenario: New application notifies the administrator

- **WHEN** a player applies to join a group
- **THEN** the administrator receives one notification linking to the review area and other accounts cannot read it

#### Scenario: Review outcome notifies the applicant

- **WHEN** the administrator approves or rejects an application
- **THEN** the applicant receives one notification showing the corresponding outcome


<!-- @trace
source: group-join-approval
updated: 2026-12-15
code:
  - apps/chess/forms.py
  - apps/chess/group_membership.py
  - apps/chess/migrations/0015_roomgroup_join_code.py
  - apps/chess/migrations/0016_roomgroup_code_default.py
  - apps/chess/migrations/0017_backfill_group_codes.py
  - apps/chess/migrations/0018_require_group_code.py
  - apps/chess/migrations/0019_groupapplication.py
  - apps/chess/models.py
  - apps/chess/static/chess/js/group_code.js
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_list.html
  - apps/chess/templates/chess/group_member_detail.html
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/core/migrations/0001_initial.py
  - apps/core/models.py
  - apps/core/notifications.py
  - apps/core/static/core/js/workspace_notifications.js
  - apps/core/templates/core/workspace.html
  - apps/core/urls.py
  - apps/core/views.py
tests:
  - apps/chess/test_group_code_migration.py
  - apps/chess/test_group_membership.py
  - apps/core/test_workspace_notifications.py
-->

---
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


<!-- @trace
source: group-conversations-and-invited-trials
updated: 2026-12-16
code:
  - apps/accounts/avatars.py
  - apps/accounts/email_backend.py
  - apps/accounts/views.py
  - apps/chess/apps.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/group_chat.py
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0029_group_chat_message.py
  - apps/chess/migrations/0030_group_chat_images.py
  - apps/chess/migrations/0031_group_game_comments.py
  - apps/chess/migrations/0032_oracle_twenty_point_scoring.py
  - apps/chess/migrations/0033_oracle_trial_invitations.py
  - apps/chess/migrations/0034_weekly_oracle_leaderboard.py
  - apps/chess/migrations/0035_oracle_trial_settled_at.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_comments.css
  - apps/chess/static/chess/js/group_chat.js
  - apps/chess/static/chess/js/group_comments.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/group_comments.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
  - apps/chess/templates/chess/weekly_oracle.html
  - apps/chess/trial_email.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/chess/weekly_oracle.py
  - apps/chess/weekly_oracle_views.py
  - apps/core/migrations/0002_group_chat_notifications.py
  - apps/core/migrations/0003_workspace_notification_retention.py
  - apps/core/models.py
  - apps/core/notifications.py
  - apps/core/static/core/css/workspace_notifications.css
  - apps/core/static/core/js/workspace_notifications.js
  - apps/core/tasks.py
  - apps/core/templates/core/workspace.html
  - apps/core/views.py
  - config/settings/base.py
tests:
  - apps/accounts/test_email_backend.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_result_display.py
  - apps/chess/test_group_chat.py
  - apps/chess/test_group_chat_client.cjs
  - apps/chess/test_group_comments.py
  - apps/chess/test_group_comments_client.cjs
  - apps/chess/test_oracle_scoring_v2.py
  - apps/chess/test_oracle_settlement.py
  - apps/chess/test_trial_email.py
  - apps/chess/test_weekly_oracle.py
  - apps/chess/test_weekly_oracle_publication.py
  - apps/core/test_workspace_notifications.cjs
  - apps/core/test_workspace_notifications.py
-->

---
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


<!-- @trace
source: group-conversations-and-invited-trials
updated: 2026-12-16
code:
  - apps/accounts/avatars.py
  - apps/accounts/email_backend.py
  - apps/accounts/views.py
  - apps/chess/apps.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/group_chat.py
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0029_group_chat_message.py
  - apps/chess/migrations/0030_group_chat_images.py
  - apps/chess/migrations/0031_group_game_comments.py
  - apps/chess/migrations/0032_oracle_twenty_point_scoring.py
  - apps/chess/migrations/0033_oracle_trial_invitations.py
  - apps/chess/migrations/0034_weekly_oracle_leaderboard.py
  - apps/chess/migrations/0035_oracle_trial_settled_at.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_comments.css
  - apps/chess/static/chess/js/group_chat.js
  - apps/chess/static/chess/js/group_comments.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/group_comments.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
  - apps/chess/templates/chess/weekly_oracle.html
  - apps/chess/trial_email.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/chess/weekly_oracle.py
  - apps/chess/weekly_oracle_views.py
  - apps/core/migrations/0002_group_chat_notifications.py
  - apps/core/migrations/0003_workspace_notification_retention.py
  - apps/core/models.py
  - apps/core/notifications.py
  - apps/core/static/core/css/workspace_notifications.css
  - apps/core/static/core/js/workspace_notifications.js
  - apps/core/tasks.py
  - apps/core/templates/core/workspace.html
  - apps/core/views.py
  - config/settings/base.py
tests:
  - apps/accounts/test_email_backend.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_result_display.py
  - apps/chess/test_group_chat.py
  - apps/chess/test_group_chat_client.cjs
  - apps/chess/test_group_comments.py
  - apps/chess/test_group_comments_client.cjs
  - apps/chess/test_oracle_scoring_v2.py
  - apps/chess/test_oracle_settlement.py
  - apps/chess/test_trial_email.py
  - apps/chess/test_weekly_oracle.py
  - apps/chess/test_weekly_oracle_publication.py
  - apps/core/test_workspace_notifications.cjs
  - apps/core/test_workspace_notifications.py
-->

---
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

<!-- @trace
source: group-conversations-and-invited-trials
updated: 2026-12-16
code:
  - apps/accounts/avatars.py
  - apps/accounts/email_backend.py
  - apps/accounts/views.py
  - apps/chess/apps.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/group_chat.py
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0029_group_chat_message.py
  - apps/chess/migrations/0030_group_chat_images.py
  - apps/chess/migrations/0031_group_game_comments.py
  - apps/chess/migrations/0032_oracle_twenty_point_scoring.py
  - apps/chess/migrations/0033_oracle_trial_invitations.py
  - apps/chess/migrations/0034_weekly_oracle_leaderboard.py
  - apps/chess/migrations/0035_oracle_trial_settled_at.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_comments.css
  - apps/chess/static/chess/js/group_chat.js
  - apps/chess/static/chess/js/group_comments.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/group_comments.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
  - apps/chess/templates/chess/weekly_oracle.html
  - apps/chess/trial_email.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/chess/weekly_oracle.py
  - apps/chess/weekly_oracle_views.py
  - apps/core/migrations/0002_group_chat_notifications.py
  - apps/core/migrations/0003_workspace_notification_retention.py
  - apps/core/models.py
  - apps/core/notifications.py
  - apps/core/static/core/css/workspace_notifications.css
  - apps/core/static/core/js/workspace_notifications.js
  - apps/core/tasks.py
  - apps/core/templates/core/workspace.html
  - apps/core/views.py
  - config/settings/base.py
tests:
  - apps/accounts/test_email_backend.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_result_display.py
  - apps/chess/test_group_chat.py
  - apps/chess/test_group_chat_client.cjs
  - apps/chess/test_group_comments.py
  - apps/chess/test_group_comments_client.cjs
  - apps/chess/test_oracle_scoring_v2.py
  - apps/chess/test_oracle_settlement.py
  - apps/chess/test_trial_email.py
  - apps/chess/test_weekly_oracle.py
  - apps/chess/test_weekly_oracle_publication.py
  - apps/core/test_workspace_notifications.cjs
  - apps/core/test_workspace_notifications.py
-->