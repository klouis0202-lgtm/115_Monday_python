# two-sided-chess-play Specification

## Purpose

Enable a player to control both sides of a standard chess game while Stockfish starts when the game is opened.

## Requirements

### Requirement: Game mode selection

When creating a game, the system SHALL offer control of both sides with Stockfish analysis, play against the computer, and manual play without live Stockfish assistance. Each mode SHALL require a White or Black selection. In manual play, the selection SHALL determine the initial board orientation and the owner SHALL control both sides in turn. Existing control-both-sides and computer games SHALL retain their modes. The server SHALL reject unsupported mode values.

#### Scenario: Create a computer game

- **WHEN** the owner chooses play against the computer and selects Black
- **THEN** the system creates a computer game with Black as the player's side

#### Scenario: Unsupported mode submitted

- **WHEN** a user submits an unsupported mode value directly
- **THEN** the system rejects the request and creates no game

#### Scenario: Open an existing control-both-sides game

- **WHEN** the owner opens a saved control-both-sides game
- **THEN** the saved game still allows control of both sides

#### Scenario: Create a game for manual play

- **WHEN** the owner selects manual play without live Stockfish assistance and chooses Black
- **THEN** the game is saved in manual mode with Black initially at the bottom of the board
- **AND** the owner can make legal moves for White and Black in turn


<!-- @trace
source: chess-move-feedback-and-replay
updated: 2026-12-16
code:
  - apps/chess/gameplay.py
  - apps/chess/group_share_views.py
  - apps/chess/manual_review.py
  - apps/chess/migrations/0023_game_mode_choices.py
  - apps/chess/migrations/0024_manual_post_game_label.py
  - apps/chess/models.py
  - apps/chess/replay_views.py
  - apps/chess/review.py
  - apps/chess/review_store.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/game_replay.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/templates/chess/partials/manual_analysis.html
  - apps/chess/templates/chess/partials/replay_board.html
  - apps/chess/templates/chess/partials/replay_summary.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/urls.py
tests:
  - apps/chess/test_computer_moves.py
  - apps/chess/test_engine.py
  - apps/chess/test_game_detail.cjs
  - apps/chess/test_game_mode.py
  - apps/chess/test_game_replay.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_manual_engine.py
  - apps/chess/test_manual_review.py
  - apps/chess/test_moves.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_views.py
  - apps/chess/test_review_worker.py
-->

---
### Requirement: Legal moves for both sides

In control-both-sides and manual games, the owner SHALL be able to move either side in turn according to standard chess rules, including castling, en passant and promotion. In all playable modes, the server SHALL validate player moves and persist the move history and current position after an accepted move. If the server rejects an illegal move, the page SHALL show a visible and accessible warning near the board and permit another attempt without altering the saved position or move history. An outdated position or a turn on which the player cannot move SHALL receive a distinct message.

#### Scenario: Both sides move

- **WHEN** the owner of a control-both-sides game moves e2 to e4 and then e7 to e5
- **THEN** both moves are saved and the restored board shows both moves

#### Scenario: Illegal or stale move

- **WHEN** a player attempts an illegal move or submits a move based on an outdated position in a supported mode
- **THEN** the system rejects it, reports the reason near the board, and preserves the saved position and move history
- **AND** a rejection for an illegal move permits another attempt

##### Example: An illegal opening move in each mode

| Mode | Attempt | Outcome |
| --- | --- | --- |
| Control both sides | White moves e2 to e5 from the starting position | Illegal move warning, unchanged position and history |
| Play against the computer as White | White moves e2 to e5 from the starting position | Illegal move warning, unchanged position and history |
| Manual play | White moves e2 to e5 from the starting position | Illegal move warning, unchanged position and history |


<!-- @trace
source: chess-move-feedback-and-replay
updated: 2026-12-16
code:
  - apps/chess/gameplay.py
  - apps/chess/group_share_views.py
  - apps/chess/manual_review.py
  - apps/chess/migrations/0023_game_mode_choices.py
  - apps/chess/migrations/0024_manual_post_game_label.py
  - apps/chess/models.py
  - apps/chess/replay_views.py
  - apps/chess/review.py
  - apps/chess/review_store.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/game_replay.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/templates/chess/partials/manual_analysis.html
  - apps/chess/templates/chess/partials/replay_board.html
  - apps/chess/templates/chess/partials/replay_summary.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/urls.py
tests:
  - apps/chess/test_computer_moves.py
  - apps/chess/test_engine.py
  - apps/chess/test_game_detail.cjs
  - apps/chess/test_game_mode.py
  - apps/chess/test_game_replay.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_manual_engine.py
  - apps/chess/test_manual_review.py
  - apps/chess/test_moves.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_views.py
  - apps/chess/test_review_worker.py
-->

---
### Requirement: Game completion
The system SHALL record the result and prevent further moves after checkmate or automatic draw. The player SHALL be able to claim an eligible draw based on available game history.

#### Scenario: Checkmate
- **WHEN** a legal move checkmates the opposing king
- **THEN** the game is marked finished with the winning side and further moves are rejected


<!-- @trace
source: play-both-sides-stockfish
updated: 2026-12-04
code:
  - apps/chess/migrations/0011_game_play.py
  - config/__init__.py
  - apps/chess/forms.py
  - apps/chess/templates/chess/game_detail.html
  - pyproject.toml
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js
  - staticfiles/chess/js/game_detail.js.gz
  - staticfiles/staticfiles.json
  - README.md
  - config/settings/dev.py
  - config/celery.py
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/templates/chess/room_detail.html
  - uv.lock
  - apps/chess/engine.py
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js.gz
  - staticfiles/chess/js/game_detail.js
  - apps/chess/static/chess/js/game_detail.js
  - .env.example
  - apps/chess/gameplay.py
  - config/settings/base.py
  - apps/chess/models.py
  - staticfiles/chess/js/game_detail.4c6292ad0dff.js
  - staticfiles/chess/js/game_detail.4c6292ad0dff.js.gz
tests:
  - apps/chess/test_engine.py
  - apps/chess/test_analysis.py
  - apps/chess/test_moves.py
  - apps/chess/test_game_mode.py
-->

---
### Requirement: Engine startup and lifecycle

Opening an accessible ongoing game in a Stockfish-enabled mode SHALL start a Stockfish process and report its readiness. The system SHALL report startup failure and allow retry, without preventing manual moves. Engine resources SHALL be released on departure or expiration of the page lease. For a manual game, the game UI and server SHALL NOT start or manage a live engine lease, run live engine analysis, or request a computer move. Direct live engine requests for a manual game SHALL be rejected before calling Stockfish. Finished manual games SHALL use the post-game analysis workflow when enabled.

#### Scenario: Engine cannot start

- **WHEN** Stockfish is missing or fails to become ready
- **THEN** the page shows an error and retry option without claiming the engine is ready

#### Scenario: Page disappears

- **WHEN** an open page stops renewing its lease
- **THEN** its engine process is stopped after the lease expires

#### Scenario: Finish and review a game with Stockfish unavailable

- **WHEN** a player creates, plays, finishes, and reopens a manual game while Stockfish is unavailable
- **THEN** the game remains playable and the completed game can be replayed from its recorded moves even when Stockfish analysis is unavailable
- **AND** manual play does not make live engine requests


<!-- @trace
source: chess-move-feedback-and-replay
updated: 2026-12-16
code:
  - apps/chess/gameplay.py
  - apps/chess/group_share_views.py
  - apps/chess/manual_review.py
  - apps/chess/migrations/0023_game_mode_choices.py
  - apps/chess/migrations/0024_manual_post_game_label.py
  - apps/chess/models.py
  - apps/chess/replay_views.py
  - apps/chess/review.py
  - apps/chess/review_store.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/game_replay.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/templates/chess/partials/manual_analysis.html
  - apps/chess/templates/chess/partials/replay_board.html
  - apps/chess/templates/chess/partials/replay_summary.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/urls.py
tests:
  - apps/chess/test_computer_moves.py
  - apps/chess/test_engine.py
  - apps/chess/test_game_detail.cjs
  - apps/chess/test_game_mode.py
  - apps/chess/test_game_replay.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_manual_engine.py
  - apps/chess/test_manual_review.py
  - apps/chess/test_moves.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_views.py
  - apps/chess/test_review_worker.py
-->

---
### Requirement: Game ownership
Only the room owner SHALL read or modify the game and start or manage its engine.

#### Scenario: Another user submits a move
- **WHEN** a non-owner submits a move or engine request
- **THEN** the system denies the request without changing the game or starting an engine

<!-- @trace
source: play-both-sides-stockfish
updated: 2026-12-04
code:
  - apps/chess/migrations/0011_game_play.py
  - config/__init__.py
  - apps/chess/forms.py
  - apps/chess/templates/chess/game_detail.html
  - pyproject.toml
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js
  - staticfiles/chess/js/game_detail.js.gz
  - staticfiles/staticfiles.json
  - README.md
  - config/settings/dev.py
  - config/celery.py
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/templates/chess/room_detail.html
  - uv.lock
  - apps/chess/engine.py
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js.gz
  - staticfiles/chess/js/game_detail.js
  - apps/chess/static/chess/js/game_detail.js
  - .env.example
  - apps/chess/gameplay.py
  - config/settings/base.py
  - apps/chess/models.py
  - staticfiles/chess/js/game_detail.4c6292ad0dff.js
  - staticfiles/chess/js/game_detail.4c6292ad0dff.js.gz
tests:
  - apps/chess/test_engine.py
  - apps/chess/test_analysis.py
  - apps/chess/test_moves.py
  - apps/chess/test_game_mode.py
-->

---
### Requirement: Check and checkmate notifications during two-sided play

After a saved move produces check or checkmate, the game page SHALL display one non-modal notification on the updated board page. The notification SHALL identify the checked side for check and the winning side for checkmate. While the page remains open, the notification SHALL close automatically after 2 seconds. The notification SHALL leave legal play available during check. The page SHALL display the notification once for the move that triggered it.

#### Scenario: A move gives check

- **WHEN** the player moves either side and the saved move puts the other side in check without ending the game
- **THEN** the updated board page displays a notification naming the checked side and closes it automatically after 2 seconds if the page remains open
- **AND** the notification allows legal replies during that time

#### Scenario: A move gives checkmate

- **WHEN** the player moves either side and the saved move ends the game by checkmate
- **THEN** the updated board page displays only a checkmate notification naming the winner and closes it automatically after 2 seconds if the page remains open

#### Scenario: An ordinary move or a draw

- **WHEN** a saved move gives neither check nor checkmate, or the game ends in a draw
- **THEN** the page displays no check or checkmate notification

#### Scenario: The player reloads the board

- **WHEN** the player reloads or reopens the game after its move notification has been shown
- **THEN** the page does not repeat that notification

<!-- @trace
source: chess-check-notifications
updated: 2026-12-06
code:
  - staticfiles/chess/js/game_review.8d6937466210.js
  - apps/chess/static/chess/js/game_detail.js
  - staticfiles/chess/js/game_review.8d6937466210.js.gz
  - staticfiles/chess/js/game_detail.17a6bff90da6.js
  - staticfiles/chess/js/game_review.js
  - apps/chess/static/chess/js/game_review.js
  - staticfiles/staticfiles.json
  - staticfiles/chess/css/game_detail.db0ca029b02f.css
  - staticfiles/chess/js/game_detail.js
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/gameplay.py
  - staticfiles/chess/js/game_detail.17a6bff90da6.js.gz
  - staticfiles/chess/js/game_review.js.gz
  - staticfiles/chess/css/game_detail.css
  - apps/chess/templates/chess/game_detail.html
  - staticfiles/chess/css/game_detail.css.gz
  - apps/chess/board.py
  - staticfiles/chess/css/game_detail.db0ca029b02f.css.gz
  - staticfiles/chess/js/game_detail.js.gz
tests:
  - apps/chess/test_moves.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_computer_moves.py
-->