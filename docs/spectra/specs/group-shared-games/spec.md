# group-shared-games Specification

## Purpose

Let players share an individual finished game inside a group so members can replay it and read its existing analysis.

## Requirements

### Requirement: Players share individual finished games

A group administrator or approved member SHALL be able to share a finished game they own with a group they administer or have joined. Each game and group pair SHALL have at most one active share. A game from a personal room SHALL be eligible for sharing. Sharing SHALL grant access only to the selected game through the group share.

#### Scenario: Share a game with a selected group

- **GIVEN** a player owns a finished game in a personal room and belongs to groups A and B
- **WHEN** the player shares it with group A and repeats the request
- **THEN** group A lists one share showing the game title, result, public sharer name, and share time
- **AND** group B lists the game only after the player separately shares it with group B

#### Scenario: Reject an ineligible share

- **WHEN** a player attempts to share an ongoing or legacy game, another player's game, or a game to a group they neither administer nor have approval to join
- **THEN** the request creates no share


<!-- @trace
source: group-shared-games
updated: 2026-12-16
code:
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0022_groupgameshare.py
  - apps/chess/models.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_review_page.py
-->

---
### Requirement: Members can replay active shares without editing

Group administrators and approved members SHALL be able to open an active share in their group and replay the recorded game from the initial position through its last move. They SHALL see the recorded result and the game's available saved analysis. Shared responses SHALL expose only data needed for the selected game and SHALL prevent use of the original room and owner-only game controls. The server SHALL recheck group eligibility and the active share on each shared list, replay and analysis request, and SHALL prevent caching of these responses.

#### Scenario: Replay a shared game

- **GIVEN** a finished game has a valid move history and an active share in the viewer's group
- **WHEN** an approved member opens the share and moves forward and backward through the recorded positions
- **THEN** the board follows the move order through the initial and final positions and shows the recorded result
- **AND** the viewer cannot make moves, start analysis, or open the original owner's room or private game

#### Scenario: Reject an unauthorized shared read

- **WHEN** a pending, rejected, removed, or unrelated player requests a shared list, replay, or analysis, or an approved member uses a share identifier from another group
- **THEN** the request returns no shared game data


<!-- @trace
source: group-shared-games
updated: 2026-12-16
code:
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0022_groupgameshare.py
  - apps/chess/models.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_review_page.py
-->

---
### Requirement: A share can be withdrawn independently

Only the sharer SHALL be able to withdraw an active share. Withdrawal SHALL remove the share from the group list and deny further requests to its replay and analysis URLs. Withdrawal SHALL preserve the original game, its analysis, and shares in other groups. Removing a member SHALL withdraw their shares in that group. Deleting the source game or target group SHALL remove the corresponding shares.

#### Scenario: Withdraw and share again

- **GIVEN** a game is shared in groups A and B
- **WHEN** the sharer withdraws it from group A and later shares it there again
- **THEN** the original group A URLs stop returning game data after withdrawal and stay invalid
- **AND** the new share appears at a new URL and the group B share stays available

#### Scenario: Membership or source ceases to exist

- **WHEN** a member is removed from a group, a shared game is deleted, or its target group is deleted
- **THEN** the affected shares are removed and their original URLs return no shared game data
- **AND** later approval of the removed player does not restore withdrawn shares

<!-- @trace
source: group-shared-games
updated: 2026-12-16
code:
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0022_groupgameshare.py
  - apps/chess/models.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_review_page.py
-->