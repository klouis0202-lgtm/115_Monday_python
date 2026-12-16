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

My Groups SHALL display groups the signed-in player administers or belongs to, with name search. Administrators and approved members SHALL be able to view the group's name and a roster showing the public display names and roles of the administrator and approved members. Pending or rejected applicants SHALL NOT appear on the roster. Approved members SHALL be able to create and view their own group rooms. Membership SHALL NOT confer group administration or access to another player's rooms or games.

#### Scenario: Approval changes group visibility

- **WHEN** a pending applicant checks My Groups before and after approval
- **THEN** the group appears only after approval and its link opens the group information and roster

#### Scenario: Membership does not grant room or management access

- **WHEN** an approved member attempts to open an administrator's room or delete the group
- **THEN** the system denies those operations

#### Scenario: Group roster shows public names and roles

- **WHEN** a group administrator or approved member opens a group with approved, pending, and rejected applications
- **THEN** the roster shows the administrator and approved members with their public display names and roles


<!-- @trace
source: player-group-rooms
updated: 2026-12-15
code:
  - apps/chess/forms.py
  - apps/chess/group_membership.py
  - apps/chess/migrations/0020_groupapplication_removed_status.py
  - apps/chess/models.py
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_member_detail.html
  - apps/chess/templates/chess/partials/delete_controls.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_form.html
  - apps/chess/templates/chess/room_list.html
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/core/static/core/css/navigation.css
  - apps/core/templates/core/home.html
  - apps/core/templates/core/partials/account_actions.html
  - apps/core/templates/core/partials/account_header.html
  - apps/core/templates/core/partials/workspace_header.html
  - apps/core/tests.py
  - templates/account/logout.html
tests:
  - apps/chess/test_group_membership.py
  - apps/chess/test_player_group_rooms.py
  - apps/chess/test_room_cache.py
  - apps/chess/test_room_list.cjs
  - apps/core/test_signed_in_navigation.py
-->

---
### Requirement: Administrators can remove approved members

The group administrator SHALL be able to remove an approved member from the roster through a confirmed, CSRF-protected POST. The server SHALL require the requesting account to administer the group and SHALL target the specific approved membership. Removing a membership SHALL revoke access to the group and its room creation while preserving the player's own rooms and games. A removed player SHALL be able to apply again and SHALL need fresh approval.

#### Scenario: Administrator removes an approved member

- **WHEN** the administrator removes an approved member
- **THEN** the member disappears from the roster and loses group access, while retaining access to their own rooms and games

#### Scenario: An unauthorized or stale removal cannot revoke membership

- **WHEN** an ordinary member requests a removal, the administrator targets their own account, or the administrator repeats a removal against an older membership after the player has rejoined
- **THEN** the current membership remains unchanged

#### Scenario: A removed player applies again

- **WHEN** a removed player requests to join again using the group code
- **THEN** the application is pending and access resumes only after the administrator approves it

<!-- @trace
source: player-group-rooms
updated: 2026-12-15
code:
  - apps/chess/forms.py
  - apps/chess/group_membership.py
  - apps/chess/migrations/0020_groupapplication_removed_status.py
  - apps/chess/models.py
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_member_detail.html
  - apps/chess/templates/chess/partials/delete_controls.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_form.html
  - apps/chess/templates/chess/room_list.html
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/core/static/core/css/navigation.css
  - apps/core/templates/core/home.html
  - apps/core/templates/core/partials/account_actions.html
  - apps/core/templates/core/partials/account_header.html
  - apps/core/templates/core/partials/workspace_header.html
  - apps/core/tests.py
  - templates/account/logout.html
tests:
  - apps/chess/test_group_membership.py
  - apps/chess/test_player_group_rooms.py
  - apps/chess/test_room_cache.py
  - apps/chess/test_room_list.cjs
  - apps/core/test_signed_in_navigation.py
-->

---
### Requirement: Group administrators can rename their groups

The group detail SHALL offer a rename form to the group administrator. A successful submission SHALL update only the group's name, preserve its join code and existing links, and show the new name in the group detail, group list, and relevant room lists on the next fetch. The server SHALL check administrator ownership on submission.

#### Scenario: An administrator renames a group with member-owned rooms

- **WHEN** the administrator submits a valid new name after another room owner has loaded a room list containing the group
- **THEN** the original group link and join code SHALL remain usable, and the next room list response SHALL show the new group name
- **AND** this SHALL include a former member's personal room list if it still contains a room assigned to the group

#### Scenario: A group rename fails validation or authorization

- **WHEN** the administrator submits a blank name, a name beyond the supported length, or a name already used by another group they administer
- **THEN** the form SHALL display the relevant validation error and preserve the stored name
- **WHEN** someone other than the administrator attempts the rename
- **THEN** the server SHALL reject the request and preserve the stored name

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