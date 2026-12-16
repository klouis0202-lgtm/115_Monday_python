# group-chat Specification

## Purpose

Give group members a private conversation on the group home page. Members can exchange text and images and catch up on earlier messages.

## Requirements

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
### Requirement: Members can expand group chat without losing their place

Group chat SHALL offer an expanded dialog that uses the same conversation and composer as the group page. Opening or closing the dialog SHALL preserve the loaded history, scroll position, draft text, selected attachment, and submission state.

#### Scenario: A member expands and closes a chat in progress

- **WHEN** a member has loaded older messages, entered a draft, selected an attachment, and activates Expand
- **THEN** the expanded chat SHALL retain the draft, attachment, history and scroll position, and continue receiving messages
- **WHEN** the member closes the dialog with the close button or Escape
- **THEN** the inline chat SHALL retain that state and focus SHALL return to Expand


<!-- @trace
source: chat-trial-navigation-and-renaming
updated: 2026-12-16
code:
  - apps/chess/challenge_views.py
  - apps/chess/forms.py
  - apps/chess/group_chat.py
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/js/group_chat.js
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/rename_form.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_group_chat.py
  - apps/chess/test_group_chat_client.cjs
  - apps/chess/test_group_rename.py
  - apps/chess/test_room_rename.py
  - apps/chess/test_room_trials.py
-->

---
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

<!-- @trace
source: chat-trial-navigation-and-renaming
updated: 2026-12-16
code:
  - apps/chess/challenge_views.py
  - apps/chess/forms.py
  - apps/chess/group_chat.py
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/js/group_chat.js
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/rename_form.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_group_chat.py
  - apps/chess/test_group_chat_client.cjs
  - apps/chess/test_group_rename.py
  - apps/chess/test_room_rename.py
  - apps/chess/test_room_trials.py
-->