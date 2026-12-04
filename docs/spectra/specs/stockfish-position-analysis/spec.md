# stockfish-position-analysis Specification

## Purpose

Provide Stockfish analysis of the current position while the player controls both sides of a chess game.

## Requirements

### Requirement: Analyze the current position

In control-both-sides games, the system SHALL automatically analyze the saved current position after an engine becomes ready and after each successful move. It SHALL display the best legal move for the side to move in standard chess notation and SHALL NOT make the move automatically. The best-move and evaluation display SHALL be unavailable in computer games.

#### Scenario: Analyze when opening an ongoing game

- **WHEN** the owner opens an ongoing control-both-sides game and the engine becomes ready
- **THEN** analysis starts for the currently saved position without requiring a move, and the page distinguishes analysis in progress from the engine's ready state

##### Example: Open an existing game after e4

- **GIVEN** the saved moves contain White's opening move e2e4 and Black is to move
- **WHEN** the owner opens the game and the engine becomes ready
- **THEN** the page requests analysis of the saved position for Black and displays a legal Black move when the analysis completes

#### Scenario: Analyze after a move

- **WHEN** a player makes a legal move in a control-both-sides game and the engine is ready
- **THEN** the page displays the best legal response for the new position

#### Scenario: Finished game

- **WHEN** the saved control-both-sides game is finished
- **THEN** the page displays that analysis is unavailable for the finished game and displays no best move

#### Scenario: Open a computer game

- **WHEN** the owner opens an ongoing computer game
- **THEN** the page displays neither a suggested move nor a position evaluation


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
### Requirement: Show white perspective evaluation
The system SHALL display the engine evaluation from White's perspective in pawns with two decimal places, with positive values favoring White and negative values favoring Black. A forced mate SHALL display the winning side and the reported mate distance instead of a pawn value.

#### Scenario: Centipawn conversion
- **WHEN** the engine reports an evaluation of 75 centipawns from White's perspective
- **THEN** the page displays +0.75 and indicates that the score is from White's perspective

#### Scenario: Mate evaluation
- **WHEN** the engine reports mate in three moves for Black from White's perspective
- **THEN** the page identifies Black as the winning side and shows mate in three moves


<!-- @trace
source: stockfish-position-analysis
updated: 2026-12-04
code:
  - apps/chess/templates/chess/room_detail.html
  - staticfiles/chess/js/game_detail.js.gz
  - apps/chess/tests.py
  - apps/chess/engine.py
  - apps/chess/models.py
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js
  - config/settings/dev.py
  - apps/chess/static/chess/js/game_detail.js
  - README.md
  - config/celery.py
  - staticfiles/chess/js/game_detail.js
  - staticfiles/staticfiles.json
  - config/__init__.py
  - config/settings/base.py
  - apps/chess/migrations/0011_game_play.py
  - pyproject.toml
  - .env.example
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/urls.py
  - apps/chess/gameplay.py
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js.gz
  - uv.lock
  - apps/chess/forms.py
tests:
  - apps/chess/test_game_mode.py
  - apps/chess/test_moves.py
  - apps/chess/test_analysis.py
  - apps/chess/test_engine.py
-->

---
### Requirement: Reject stale analysis
The system SHALL associate results with the saved position and SHALL NOT display a result for an earlier position after the game changes.

#### Scenario: Position changes during analysis
- **WHEN** a move changes the saved position before an earlier analysis completes
- **THEN** the old result is discarded and the new position can be analyzed


<!-- @trace
source: stockfish-position-analysis
updated: 2026-12-04
code:
  - apps/chess/templates/chess/room_detail.html
  - staticfiles/chess/js/game_detail.js.gz
  - apps/chess/tests.py
  - apps/chess/engine.py
  - apps/chess/models.py
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js
  - config/settings/dev.py
  - apps/chess/static/chess/js/game_detail.js
  - README.md
  - config/celery.py
  - staticfiles/chess/js/game_detail.js
  - staticfiles/staticfiles.json
  - config/__init__.py
  - config/settings/base.py
  - apps/chess/migrations/0011_game_play.py
  - pyproject.toml
  - .env.example
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/urls.py
  - apps/chess/gameplay.py
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js.gz
  - uv.lock
  - apps/chess/forms.py
tests:
  - apps/chess/test_game_mode.py
  - apps/chess/test_moves.py
  - apps/chess/test_analysis.py
  - apps/chess/test_engine.py
-->

---
### Requirement: Analysis availability and authorization

Only the game owner with an active engine lease SHALL request analysis of a control-both-sides game. The page SHALL show analysis progress and a retry control on failure or engine unavailability, and manual moves SHALL remain available in that mode.

#### Scenario: Engine fails

- **WHEN** analysis times out or the engine exits in a control-both-sides game
- **THEN** the page reports failure, offers retry, and does not present stale analysis

#### Scenario: Another user requests analysis

- **WHEN** a user who does not own the game requests analysis
- **THEN** the request is denied without exposing the position or launching a search

#### Scenario: Direct analysis request for a computer game

- **WHEN** the owner of a computer game requests analysis using an active lease
- **THEN** the request is denied without returning a suggested move or starting an analysis search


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
### Requirement: Explain the best move in Traditional Chinese

For each displayed best move, the system SHALL retain standard chess notation and display a plain-language Traditional Chinese explanation directly below it in the game analysis panel. The explanation SHALL describe the side to move, the moving piece, and its origin and destination squares. It SHALL describe captures, en passant, promotion, and castling when applicable. It SHALL identify the captured piece, the promotion piece, or the castling side and both pieces' square pairs, as applicable. It SHALL identify a check or checkmate delivered by the recommended move. The explanation SHALL follow the same position validity and visibility rules as the best move. The evaluation SHALL continue to follow the White perspective requirement.

#### Scenario: Identify the recommended move for either side

- **WHEN** the current position has a valid analysis result
- **THEN** the panel displays the standard notation and a Traditional Chinese sentence identifying the recommended side, piece and coordinates beneath it, alongside the existing White-perspective evaluation

##### Example: Recommendations for White and Black

| Position and move | Expected explanation |
| --- | --- |
| White to move, g1f3 | White knight moves from g1 to f3 |
| Black to move after e2e4, e7e5 | Black pawn moves from e7 to e5 |

#### Scenario: Explain special actions and immediate consequences

- **WHEN** the recommended move captures, captures en passant, promotes, castles, gives check, gives checkmate, or combines applicable actions
- **THEN** the explanation includes each applicable detail, including the off-destination pawn for en passant and both the king and rook movements for either castling side

##### Example: White captures en passant

- **GIVEN** the game begins with e2e4, a7a6, e4e5, d7d5
- **WHEN** analysis recommends e5d6
- **THEN** the explanation identifies White's pawn moving from e5 to d6 and capturing the Black pawn on d5 en passant

#### Scenario: Clear an unavailable or outdated explanation

- **WHEN** a new analysis is pending, an earlier result becomes stale, the analysis fails, or the game finishes
- **THEN** the panel displays no explanation for an unavailable or outdated best move, and a later valid result displays the explanation for its own move

##### Example: White's recommendation clears after White moves

- **GIVEN** the panel displays White's recommendation g1f3
- **WHEN** White plays g1f3 and Black's analysis begins
- **THEN** the White recommendation's explanation is absent while Black's analysis is pending

<!-- @trace
source: explain-stockfish-moves-in-chinese
updated: 2026-12-04
code:
  - staticfiles/chess/js/game_detail.js.gz
  - apps/chess/models.py
  - apps/chess/tests.py
  - apps/chess/forms.py
  - pyproject.toml
  - apps/chess/gameplay.py
  - README.md
  - apps/chess/templates/chess/room_detail.html
  - .env.example
  - staticfiles/chess/js/game_detail.4c6292ad0dff.js.gz
  - apps/chess/static/chess/js/game_detail.js
  - config/celery.py
  - config/settings/base.py
  - apps/chess/engine.py
  - apps/chess/migrations/0011_game_play.py
  - config/settings/dev.py
  - apps/chess/urls.py
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js
  - staticfiles/chess/js/game_detail.115b6e1bdad3.js.gz
  - apps/chess/templates/chess/game_detail.html
  - staticfiles/chess/js/game_detail.js
  - staticfiles/staticfiles.json
  - config/__init__.py
  - staticfiles/chess/js/game_detail.4c6292ad0dff.js
  - uv.lock
tests:
  - apps/chess/test_analysis.py
  - apps/chess/test_engine.py
  - apps/chess/test_game_mode.py
  - apps/chess/test_moves.py
-->