# oracle-temple-site-theme Specification

## Purpose

Unify ChessOracle's product pages under the Oracle Temple theme while keeping page controls and information usable on narrow screens.

## Requirements

### Requirement: Oracle Temple product theme coverage

The application SHALL present a consistent dark violet and gold Oracle Temple theme across the workspace, greeting, group, room, game, replay, trial, standings, and non-login account screens. Decorative glow SHALL preserve the readability and operation of content, controls, and status indicators. The public landing and login screens SHALL retain their existing presentation.

#### Scenario: A player moves between product areas

- **WHEN** a player opens the workspace, a group or room, a game or replay, a trial or standings, and an account management screen
- **THEN** the screens show the Oracle Temple theme and their existing links, controls, and status information remain usable

#### Scenario: A visitor opens an excluded entry screen

- **WHEN** a visitor opens the public landing or login screen
- **THEN** that screen retains its existing presentation without the product theme


<!-- @trace
source: sitewide-oracle-temple-theme
updated: 2026-12-16
code:
  - apps/chess/static/chess/css/challenge.css
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/css/group_home.css
  - apps/chess/static/chess/css/weekly_oracle.css
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/confirm_record_delete.html
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/game_replay.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_form.html
  - apps/chess/templates/chess/group_list.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/delete_controls.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
  - apps/chess/templates/chess/rename_form.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_form.html
  - apps/chess/templates/chess/room_list.html
  - apps/chess/templates/chess/room_trial_create.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/templates/chess/weekly_oracle.html
  - apps/core/static/core/css/oracle_temple.css
  - apps/core/templates/core/greeting.html
  - apps/core/templates/core/workspace.html
  - apps/core/templates/core/workspace_base.html
  - templates/account/display_name.html
  - templates/account/logout.html
  - templates/account/signup.html
  - templates/allauth/layouts/base.html
  - templates/partials/oracle_temple.html
tests:
  - apps/chess/test_group_home.py
-->

---
### Requirement: Usable layouts across viewport widths

Covered screens SHALL keep text and controls readable and usable without page-wide horizontal scrolling at viewport widths of 320, 390, 768, and 1440 CSS pixels. Long labels and validation messages SHALL remain readable. Wide tables that need horizontal scrolling SHALL confine it to their own containers. Game and replay boards SHALL remain square and fully visible, and their move list and analysis controls SHALL remain reachable.

#### Scenario: A player uses chess controls on a narrow screen

- **GIVEN** a 320 CSS pixel viewport
- **WHEN** a player opens a game or replay and uses its board and move controls
- **THEN** the board fits the viewport, its squares remain square, and the move controls and analysis are reachable without scrolling the whole page sideways

#### Scenario: A long name or an error appears on a narrow screen

- **GIVEN** a 320 CSS pixel viewport
- **WHEN** a covered page shows a long group name or a form displays a long validation message
- **THEN** the text remains readable and the nearby actions remain visible and operable without page-wide horizontal scrolling

#### Scenario: A player uses keyboard navigation

- **WHEN** a player tabs through links, buttons, or form fields on a covered screen
- **THEN** the focused control has a visible outline and remains operable

#### Scenario: A player reads a wide table on a narrow screen

- **GIVEN** a covered page with a table wider than its available content area
- **WHEN** the player scrolls horizontally to read the remaining columns
- **THEN** the table scrolls within its container and the page stays within the viewport

<!-- @trace
source: sitewide-oracle-temple-theme
updated: 2026-12-16
code:
  - apps/chess/static/chess/css/challenge.css
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/css/group_home.css
  - apps/chess/static/chess/css/weekly_oracle.css
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/confirm_record_delete.html
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/game_replay.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_form.html
  - apps/chess/templates/chess/group_list.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/delete_controls.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
  - apps/chess/templates/chess/rename_form.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_form.html
  - apps/chess/templates/chess/room_list.html
  - apps/chess/templates/chess/room_trial_create.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/templates/chess/weekly_oracle.html
  - apps/core/static/core/css/oracle_temple.css
  - apps/core/templates/core/greeting.html
  - apps/core/templates/core/workspace.html
  - apps/core/templates/core/workspace_base.html
  - templates/account/display_name.html
  - templates/account/logout.html
  - templates/account/signup.html
  - templates/allauth/layouts/base.html
  - templates/partials/oracle_temple.html
tests:
  - apps/chess/test_group_home.py
-->