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

The workspace home SHALL offer an upper-right notification control. The control SHALL show a white dot and an accessible unread indication when the signed-in account has unread notifications. Opening the panel SHALL mark only notifications successfully displayed to that account as read.

#### Scenario: Opening the panel clears the displayed unread notifications

- **WHEN** an account opens the panel and successfully views all of its unread notifications
- **THEN** the white dot clears and marking the notifications as read leaves any pending applications unchanged

#### Scenario: A new notification arrives while reading

- **WHEN** a notification arrives after the panel loads but before displayed notifications are marked as read
- **THEN** the new notification remains unread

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