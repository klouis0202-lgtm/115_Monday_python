# single-sided-chess-play Specification

## Purpose

Allow a player to choose a side in a standard chess game and play against Stockfish as the opposing side.

## Requirements

### Requirement: Player selects Stockfish strength

When creating a computer game, the system SHALL offer Beginner, Intermediate and Maximum strength, with Beginner selected by default. The server SHALL validate the choice, save it with the computer game, and use the saved choice for every computer move, including after reopening the game or retrying a failed search. The strength selector SHALL be available only for computer games.

#### Scenario: Default strength

- **WHEN** the owner creates a computer game with the default choice
- **THEN** the game saves Beginner strength

#### Scenario: Reopen a game and retry a move

- **GIVEN** a computer game was created with Intermediate strength
- **WHEN** the owner reopens the game and retries a failed computer turn
- **THEN** each search uses Intermediate strength

#### Scenario: Invalid strength at creation

- **WHEN** the owner submits a computer game with an unsupported strength value
- **THEN** the system rejects the submission and creates no game

#### Scenario: Create a control-both-sides game

- **WHEN** the owner selects control of both sides
- **THEN** the form hides the strength selector and the game saves without a computer strength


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
### Requirement: Player controls the selected side

In an ongoing computer game, the owner SHALL be able to submit legal moves only when the saved position is on the player's turn. The page SHALL prevent manual moves while the computer is to move. Any eligible draw claim by the owner SHALL be made on the player's turn.

#### Scenario: Player opens as White

- **WHEN** the owner opens a computer game from the standard starting position as White
- **THEN** the player can make the first move and the computer waits for White's move

#### Scenario: Manual move submitted for the computer

- **WHEN** the owner directly submits a legal move while the saved position is on the computer's turn
- **THEN** the server rejects the request and preserves the current position and move history

#### Scenario: Draw claim submitted on the computer turn

- **WHEN** the owner directly submits a draw claim during the computer's turn
- **THEN** the server rejects the claim and preserves the ongoing game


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
### Requirement: Stockfish plays the opposing side

When an ongoing computer game is open and the saved position is on the computer's turn, the page SHALL automatically request a computer move as soon as the engine is ready. The server SHALL accept the request only from the owner with an active lease for that game. Stockfish SHALL search the saved position at the skill setting corresponding to the game's saved strength. The game SHALL use the engine's minimum skill for Beginner, a middle setting for Intermediate, and maximum skill for Maximum. The server SHALL apply exactly the legal move returned by the search and save the move, position and resulting game status.

#### Scenario: Player opens as Black

- **WHEN** the owner opens a computer game from the standard starting position as Black and Stockfish is ready
- **THEN** the computer plays White's opening move and the player can then play Black

##### Example: Stockfish chooses e2e4

- **GIVEN** the standard starting position and the player controls Black
- **WHEN** Stockfish returns e2e4 as its final move
- **THEN** the saved move history contains e2e4 as its first move and Black is to move

#### Scenario: Computer replies to the player

- **WHEN** the player saves a legal move that leaves the game ongoing and passes the turn to the computer
- **THEN** Stockfish searches that saved position and the server saves its returned legal move

#### Scenario: A computer move ends the game

- **WHEN** the computer's move produces checkmate or an automatic draw
- **THEN** the server saves the outcome and rejects further moves

#### Scenario: A player move ends the game

- **WHEN** the player saves a move that finishes the game
- **THEN** the page does not request a computer move

#### Scenario: Unauthorized computer move request

- **WHEN** a request comes from a non-owner or lacks an active lease for the game
- **THEN** the server denies the request without launching a search or changing the game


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
### Requirement: Computer turns can be retried safely

The page SHALL show when the computer is thinking. If the engine fails to start, times out, cannot apply the saved strength, or fails to return a legal move, the page SHALL show an error and offer retry. The server SHALL preserve the saved position and history on failure and SHALL reject a result if the game has advanced or finished since the search started.

#### Scenario: Retry after a search failure

- **WHEN** the computer search fails and the player retries from the same saved position
- **THEN** the saved player move remains in the history and the computer searches the saved position again

#### Scenario: Reopen during a computer turn

- **WHEN** the owner reopens an ongoing game saved on the computer's turn
- **THEN** the page requests a computer move after the engine becomes ready

#### Scenario: Two requests search the same position

- **WHEN** two requests race to play the same computer turn
- **THEN** at most one move is saved for that turn and any late result leaves the newer state intact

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
### Requirement: Check and checkmate notifications during computer play

After a saved move produces check or checkmate, the game page SHALL display one non-modal notification on the updated board page. The notification SHALL identify the checked side for check and the winning side for checkmate. While the page remains open, the notification SHALL close automatically after 2 seconds. The notification SHALL leave legal play available during check. The page SHALL display the notification once for the move that triggered it.

#### Scenario: A move gives check

- **WHEN** the player or Stockfish moves and the saved move puts the other side in check without ending the game
- **THEN** the updated board page displays a notification naming the checked side and closes it automatically after 2 seconds if the page remains open
- **AND** the notification allows legal replies during that time

#### Scenario: A move gives checkmate

- **WHEN** the player or Stockfish moves and the saved move ends the game by checkmate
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