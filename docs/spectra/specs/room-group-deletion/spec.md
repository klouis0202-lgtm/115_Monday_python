# room-group-deletion Specification

## Purpose

Let users delete their own rooms and groups with clear confirmation and consequences.

## Requirements

### Requirement: Users can select and confirm deletion
The system SHALL provide delete-room and delete-group controls next to the create-room action on both room-list surfaces. Each control SHALL allow selection of one owned target; the current group SHALL be preselected on its detail page. Controls SHALL have a white background and turn red on pointer hover. Before deletion the system SHALL display the selected name and its consequences and request confirmation; cancellation SHALL leave data unchanged.

#### Scenario: Cancel deletion
- **WHEN** the user cancels the confirmation for a selected target
- **THEN** no deletion request is sent and the target remains available

#### Scenario: Confirm a room deletion
- **WHEN** the user confirms deletion of an owned room
- **THEN** the room and its games are deleted and the room list refreshes

#### Scenario: Confirm a group deletion
- **WHEN** the user confirms deletion of an owned group
- **THEN** the group is deleted and its rooms remain with no group; if viewing that group, the user returns to the group list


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