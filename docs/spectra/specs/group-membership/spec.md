# group-membership Specification

## Purpose

Players use group codes to request membership. Group administrators decide who can join.

## Requirements

### Requirement: Server-generated group codes

The system SHALL generate a unique group code for each new and existing group. The group creator SHALL be its administrator. The administrator SHALL be able to copy the code. Group creation and editing SHALL NOT accept a user-supplied code.

#### Scenario: Creating a group always generates its code

- **WHEN** a signed-in player creates a group and includes a custom code in the submission
- **THEN** the server assigns a unique generated code and only the administrator can view and copy it

#### Scenario: Existing groups receive codes

- **WHEN** the upgrade migrates existing groups
- **THEN** each receives a distinct code while keeping its creator and room associations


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
### Requirement: Joining requires administrator approval

Signed-in players SHALL be able to submit a code from My Groups. A valid submission SHALL create one pending application for that account and group. Invalid codes SHALL create no application. The administrator SHALL be the only account permitted to approve or reject a pending application. Each application SHALL have at most one final outcome.

#### Scenario: Repeated application stays pending once

- **WHEN** a player submits a valid code and repeats the submission before review
- **THEN** the administrator sees one pending application and the player has no membership

#### Scenario: Administrator approves or rejects

- **WHEN** an administrator decides a pending application
- **THEN** approval grants membership and rejection leaves the player outside the group

#### Scenario: Non-administrator tries to review

- **WHEN** the applicant or another non-administrator submits a review action
- **THEN** the application retains its previous state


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
### Requirement: Approved members can see basic group information

My Groups SHALL display groups the signed-in player administers or belongs to, with name search. Approved members SHALL be able to view their group's name and their membership status. Group membership SHALL NOT confer group administration or access to group rooms or games.

#### Scenario: Approval changes group visibility

- **WHEN** a pending applicant checks My Groups before and after approval
- **THEN** the group appears only after approval and its link opens basic group information

#### Scenario: Membership does not grant room or management access

- **WHEN** an approved member attempts to open an administrator's room or delete the group
- **THEN** the system denies those operations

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