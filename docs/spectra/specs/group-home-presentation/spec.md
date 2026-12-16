# group-home-presentation Specification

## Purpose

Make a group home page a usable starting point for its members to open rooms and trials, browse shared games, read chat, and find the weekly standings.

## Requirements

### Requirement: Group home provides direct access to member actions

The group home SHALL give its administrator and approved members direct access to room creation, group trials, shared games, and chat from the group overview. It SHALL retain access to the member list, existing rooms, and authorized management operations. The compact layout SHALL provide in-page shortcuts to chat and shared games.

#### Scenario: A member opens chat from a narrow viewport

- **GIVEN** an approved member has opened the group home in its compact layout
- **WHEN** the member activates the chat shortcut
- **THEN** the shortcut takes the member to the existing group chat with its message history, composer, and expand control

#### Scenario: A management notification still reaches its destination

- **GIVEN** an administrator has an existing notification linked to the member or application section
- **WHEN** the administrator follows the notification
- **THEN** the group home reaches the corresponding section with its existing authorized actions


<!-- @trace
source: group-home-oracle-temple
updated: 2026-12-16
code:
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_home.css
  - apps/chess/static/chess/js/group_home.js
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
tests:
  - apps/chess/test_group_home.py
  - apps/chess/test_group_home_client.cjs
-->

---
### Requirement: Group home preview uses the existing shared-game access

The group home SHALL provide a shared-game preview of up to three current entries from the authorized group shared-games list in its existing order. Each preview entry SHALL show the game title, result, public sharer name and game date, with a link to the existing shared replay. The group home SHALL retain a direct link to the full shared-games page independently of preview availability.

#### Scenario: Preview shows the first three visible shares

- **GIVEN** the authorized shared-games page lists four entries, newest first
- **WHEN** the group home loads the preview
- **THEN** the first three entries appear in the same order
- **AND** each link opens the same shared replay as its full-list counterpart

#### Scenario: Removed and revoked shares are excluded

- **GIVEN** a share or its underlying game is no longer available to the current member in the authorized list
- **WHEN** the group home loads the preview
- **THEN** the preview excludes the unavailable share

#### Scenario: Empty or unavailable preview retains access to the list

- **WHEN** the authorized list is empty or the preview cannot be loaded
- **THEN** the group home shows the applicable empty or unavailable state and keeps the full-list link available
- **AND** no preview entry is shown for an unauthorized or unrecognized response


<!-- @trace
source: group-home-oracle-temple
updated: 2026-12-16
code:
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_home.css
  - apps/chess/static/chess/js/group_home.js
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
tests:
  - apps/chess/test_group_home.py
  - apps/chess/test_group_home_client.cjs
-->

---
### Requirement: Narrow group home preserves readable content and controls

The compact group home SHALL allow a member to read and operate chat, shared games and the weekly standings without horizontal scrolling, including at a viewport width of 320 CSS pixels. The standings SHALL preserve their rank, player, average and trial count labels in the compact layout.

#### Scenario: Long content fits a narrow viewport

- **GIVEN** a 320 CSS pixel viewport, a long game title, a chat message containing a long URL and an image, and standings with a long player name
- **WHEN** a member browses the group home
- **THEN** the content stays within the visible width or wraps, and the controls and standings values remain reachable without horizontal scrolling


<!-- @trace
source: group-home-oracle-temple
updated: 2026-12-16
code:
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_home.css
  - apps/chess/static/chess/js/group_home.js
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
tests:
  - apps/chess/test_group_home.py
  - apps/chess/test_group_home_client.cjs
-->

---
### Requirement: Group home identifies the weekly leaders from existing standings

The group home SHALL identify every published rank-one entry as a leader without changing rank, order, score or trial count. Pending and empty standings SHALL retain their corresponding status and SHALL NOT show a leader.

#### Scenario: Published standings have tied leaders

- **GIVEN** the existing standings assign ranks 1, 1 and 3
- **WHEN** the group home displays the table
- **THEN** both rank-one rows receive the leader indicator and the rank-three row does not

#### Scenario: Standings are pending or empty

- **WHEN** the group home displays pending or empty standings
- **THEN** it preserves the corresponding status without identifying a leader

<!-- @trace
source: group-home-oracle-temple
updated: 2026-12-16
code:
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_home.css
  - apps/chess/static/chess/js/group_home.js
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
tests:
  - apps/chess/test_group_home.py
  - apps/chess/test_group_home_client.cjs
-->