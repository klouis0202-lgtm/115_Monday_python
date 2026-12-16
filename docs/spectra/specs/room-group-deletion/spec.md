# room-group-deletion Specification

## Purpose

Let users delete their own rooms and groups with clear confirmation and consequences.

## Requirements

### Requirement: Users can select and confirm deletion

The system SHALL provide delete-room and delete-group controls next to the create-room action on both room-list surfaces. Each control SHALL allow selection of one owned target. The current group SHALL be preselected on its detail page. Controls SHALL have a white background and turn red on pointer hover. Before deletion the system SHALL display the selected name and its consequences and request confirmation. Cancellation SHALL leave data unchanged.

#### Scenario: Cancel deletion

- **WHEN** the user cancels the confirmation for a selected target
- **THEN** no deletion request is sent and the target remains available

#### Scenario: Confirm a room deletion

- **WHEN** the user confirms deletion of an owned room
- **THEN** the room list refreshes without the room, which is excluded from both private and group lists and room search
- **AND** the room, its games, game analysis, and room trials remain stored
- **AND** the deleted room and its contents are unavailable through player-facing lists and direct URLs, including shared games and room trial history

#### Scenario: Confirm a group deletion

- **WHEN** the user confirms deletion of an owned group
- **THEN** the group is deleted and its rooms remain with no group
- **AND** if viewing that group, the user returns to the group list


<!-- @trace
source: shared-replay-events-and-game-visibility
updated: 2026-12-16
code:
  - apps/chess/challenge_views.py
  - apps/chess/forms.py
  - apps/chess/gameplay.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0028_revoke_record_access.py
  - apps/chess/models.py
  - apps/chess/replay_views.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/room_delete.js
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/confirm_record_delete.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/date_filter_field.html
  - apps/chess/templates/chess/partials/trial_created_at.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_record_access.py
  - apps/chess/test_room_list.cjs
-->

---
### Requirement: Deletion enforces ownership and safe methods
The system SHALL accept deletion only via CSRF-protected POST for targets owned by the authenticated user. It SHALL return 404 for absent or other users' targets, reject GET deletion, and display a failure message without claiming success when deletion fails.

#### Scenario: Another user's target
- **WHEN** a user submits deletion for a room or group owned by someone else
- **THEN** the system returns 404 and leaves the target unchanged

#### Scenario: Delete endpoint receives GET
- **WHEN** a deletion endpoint receives GET
- **THEN** no data is deleted

<!-- @trace
source: ajax-room-lists-and-deletion
updated: 2026-11-23
code:
  - apps/chess/templates/chess/group_detail.html
  - staticfiles/chess/js/room_list.js
  - pyproject.toml
  - apps/chess/views.py
  - staticfiles/chess/js/room_delete.js
  - uv.lock
  - apps/chess/tests.py
  - staticfiles/chess/js/room_delete.9675b1326159.js.gz
  - apps/chess/static/chess/js/room_list.js
  - apps/chess/templates/chess/partials/room_list_content.html
  - staticfiles/chess/js/room_list.f6295a1674f9.js
  - apps/chess/templates/chess/partials/delete_controls.html
  - staticfiles/chess/js/room_delete.9675b1326159.js
  - staticfiles/chess/js/room_list.js.gz
  - apps/chess/static/chess/js/room_delete.js
  - apps/chess/urls.py
  - staticfiles/chess/js/room_delete.js.gz
  - apps/chess/templates/chess/room_list.html
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/room_list.f6295a1674f9.js.gz
  - test-api.py
-->

---
### Requirement: Group pages scope room deletion to the current group

The group page SHALL offer only rooms owned by the group administrator within the current group for room deletion. The group-scoped deletion endpoint SHALL verify the authenticated administrator, room ownership and room group before deleting. Requests targeting rooms outside the current group or owned by someone else SHALL return 404. My Rooms SHALL continue to allow the user to delete their own rooms across groups and without a group.

#### Scenario: Group room deletion lists only the administrator's rooms in that group

- **WHEN** an administrator opens room deletion from a group page
- **THEN** the choices contain only their rooms in the current group

#### Scenario: Group room deletion rejects rooms from other scopes

- **WHEN** a group-scoped request targets a room in another group, an ungrouped room, or a room owned by another player
- **THEN** the endpoint returns 404 and leaves the room unchanged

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