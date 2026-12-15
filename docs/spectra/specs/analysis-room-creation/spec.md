# analysis-room-creation Specification

## Purpose

Players can create personal analysis rooms or their own rooms within player groups.

## Requirements

### Requirement: Group members can create their own rooms

Signed-in players SHALL be able to create a room without a group. Group administrators and approved members SHALL be able to create their own rooms in a group directly from its detail page. The server SHALL recheck eligibility when the form is submitted, assign ownership to the signed-in creator, and use the group in the direct creation route as the room's group. My Groups SHALL provide the player-group creation link. My Rooms and room creation forms SHALL omit group creation links.

#### Scenario: Member creates from a group page

- **WHEN** an approved member opens a group and saves a valid room from its creation link
- **THEN** the room belongs to that group and is owned by the member

#### Scenario: Unauthorized or forged group selection

- **WHEN** a player without group eligibility opens its room creation URL or submits a forged group selection
- **THEN** the system denies the request and creates no room in that group

#### Scenario: Players find group creation in My Groups

- **WHEN** a signed-in player opens My Groups, My Rooms and a room creation form
- **THEN** the group creation link appears in My Groups only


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
### Requirement: Player room screens omit special rules

Player room creation and room detail screens SHALL exclude special rules. Room creation SHALL ignore any special-rule values supplied in a submission and SHALL keep access to previously created rooms.

#### Scenario: Legacy form submission includes special rules

- **WHEN** a player supplies special-rule values with an otherwise valid room creation submission
- **THEN** the room stores no selected special rules, and its room detail omits the special rules section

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