# two-sided-chess-play Specification

## Purpose

Enable a player to control both sides of a standard chess game while Stockfish starts when the game is opened.

## Requirements

### Requirement: Game mode selection

When creating a game, the system SHALL offer control of both sides and play against the computer. Both modes SHALL require the player to choose White or Black. Existing control-both-sides games SHALL retain their mode. The server SHALL reject unsupported mode values.

#### Scenario: Create a computer game

- **WHEN** the owner chooses play against the computer and selects Black
- **THEN** the system creates a computer game with Black as the player's side

#### Scenario: Unsupported mode submitted

- **WHEN** a user submits an unsupported mode value directly
- **THEN** the system rejects the request and creates no game

#### Scenario: Open an existing control-both-sides game

- **WHEN** the owner opens a saved control-both-sides game
- **THEN** the saved game still allows control of both sides


<!-- @trace
source: single-sided-chess-play
updated: 2026-12-04
code:
  - staticfiles/chess/js/game_detail.js
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/chess/gameplay.py
  - apps/chess/migrations/0012_game_computer_strength.py
  - apps/chess/board.py
  - apps/chess/forms.py
  - staticfiles/chess/js/game_detail.js.gz
  - staticfiles/staticfiles.json
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/templates/chess/game_detail.html
  - .gitattributes
  - staticfiles/chess/js/game_detail.a802cb8b2d6e.js
  - staticfiles/chess/js/game_detail.a802cb8b2d6e.js.gz
  - apps/chess/engine.py
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/models.py
tests:
  - apps/chess/test_game_mode.py
  - apps/chess/test_engine.py
  - apps/chess/test_moves.py
  - apps/chess/test_analysis.py
  - apps/chess/test_computer_moves.py
-->

---
### Requirement: Legal moves for both sides

In control-both-sides games, the owner SHALL be able to move either side in turn according to standard chess rules, including castling, en passant and promotion. The server SHALL validate moves and persist the move history and current position.

#### Scenario: Both sides move

- **WHEN** the owner of a control-both-sides game moves e2 to e4 and then e7 to e5
- **THEN** both moves are saved and the restored board shows both moves

#### Scenario: Illegal or stale move

- **WHEN** a move in a control-both-sides game is illegal or based on an outdated position
- **THEN** the system rejects it, reports the error, and preserves the current position


<!-- @trace
source: single-sided-chess-play
updated: 2026-12-04
code:
  - staticfiles/chess/js/game_detail.js
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/chess/gameplay.py
  - apps/chess/migrations/0012_game_computer_strength.py
  - apps/chess/board.py
  - apps/chess/forms.py
  - staticfiles/chess/js/game_detail.js.gz
  - staticfiles/staticfiles.json
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/templates/chess/game_detail.html
  - .gitattributes
  - staticfiles/chess/js/game_detail.a802cb8b2d6e.js
  - staticfiles/chess/js/game_detail.a802cb8b2d6e.js.gz
  - apps/chess/engine.py
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/models.py
tests:
  - apps/chess/test_game_mode.py
  - apps/chess/test_engine.py
  - apps/chess/test_moves.py
  - apps/chess/test_analysis.py
  - apps/chess/test_computer_moves.py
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
Opening an accessible game SHALL start a Stockfish process and report its readiness. The system SHALL report startup failure and allow retry, without preventing manual moves. Engine resources SHALL be released on departure or expiration of the page lease.

#### Scenario: Engine cannot start
- **WHEN** Stockfish is missing or fails to become ready
- **THEN** the page shows an error and retry option without claiming the engine is ready

#### Scenario: Page disappears
- **WHEN** an open page stops renewing its lease
- **THEN** its engine process is stopped after the lease expires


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