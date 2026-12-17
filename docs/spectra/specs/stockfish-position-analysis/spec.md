# stockfish-position-analysis Specification

## Purpose

Provide Stockfish analysis of the current position while the player controls both sides of a chess game.

## Requirements

### Requirement: Analyze the current position

In control-both-sides games, the system SHALL automatically analyze the saved current position once the engine is ready and after each successful move. The board sidebar SHALL show up to three distinct legal candidate moves for the side to move, in Stockfish rank order, using standard chess notation and showing each candidate's projected White-perspective evaluation. The first row SHALL be identified as the Stockfish best move and SHALL retain its Traditional Chinese move explanation. When only one or two legal moves exist, successful analysis SHALL display that number of candidates. In an ongoing computer game, the page SHALL provide a keyboard-operable control to show or hide Stockfish advice at any turn. Advice SHALL be hidden by default and the setting SHALL persist for that game across moves and reloads in the same tab when tab storage is available. While advice is enabled, the page SHALL request live analysis during the player's turn when the engine is ready, including after the computer's move, and display a single best legal move in standard chess notation with its White-perspective evaluation and Traditional Chinese explanation. While advice is hidden, the page SHALL initiate no new suggestion requests, display no suggestion, evaluation, explanation, progress, or retry state, and ignore outstanding suggestion responses. If tab storage is unavailable, the control SHALL work for the current page and the default SHALL apply on reload. Live analysis SHALL NOT play any suggested move. During the computer's turn, the existing computer move flow SHALL play at the configured strength and the sidebar SHALL NOT show a recommendation for the computer's position. Manual games SHALL have no live analysis.

#### Scenario: Analyze when opening an ongoing game

- **WHEN** the owner opens an ongoing control-both-sides game and the engine becomes ready
- **THEN** analysis starts for the currently saved position without requiring a move, and the page distinguishes analysis in progress from the engine's ready state

##### Example: Open an existing game after e4

- **GIVEN** the saved moves contain White's opening move e2e4 and Black is to move
- **WHEN** the owner opens the game and the engine becomes ready
- **THEN** the page requests analysis of the saved position for Black and displays three ranked legal Black candidates with separate evaluations when the analysis completes successfully

#### Scenario: Analyze after a move

- **WHEN** a player makes a legal move in a control-both-sides game and the game remains ongoing
- **THEN** the sidebar identifies the next side to move and displays the ranked legal candidates and their White-perspective evaluations after the engine is ready and analysis succeeds

##### Example: Compare Black responses after e4

- **GIVEN** White played e4 and Stockfish ranks c5, e5 and e6 with White-perspective centipawn scores of 18, 25 and 42 respectively
- **WHEN** the sidebar displays the analysis
- **THEN** it shows c5 with +0.18 and the best-move label, followed by e5 with +0.25 and e6 with +0.42

#### Scenario: Fewer than three legal responses

- **WHEN** the side to move has only one or two legal moves and analysis succeeds
- **THEN** the sidebar shows exactly the available legal moves with their respective evaluations and marks the first as best

#### Scenario: Pending or unavailable candidates

- **WHEN** analysis is pending, the result is stale, or the search fails to return an evaluated candidate for each requested rank
- **THEN** the sidebar shows no candidate rows, uses the applicable progress or failure state, and allows legal play to continue

#### Scenario: Finished game

- **WHEN** the saved game is finished
- **THEN** the page displays that live analysis is unavailable and displays no candidate or best move
- **AND** a finished computer game has no live advice toggle and its post-game review remains available through the existing flow

#### Scenario: Open a computer game with advice hidden

- **GIVEN** the tab has no saved advice setting for the game
- **WHEN** the owner opens an ongoing computer game and reaches the player's turn
- **THEN** the advice control offers to show advice and the page sends no live suggestion request
- **AND** the player can make a legal move

#### Scenario: Toggle advice during the player's turn

- **WHEN** the owner selects show advice during their turn and the engine is ready
- **THEN** the page requests advice for the saved position and successful analysis shows a single legal recommendation, its evaluation, and its explanation
- **AND** selecting hide immediately clears the advice and its analysis status without making a move

#### Scenario: Toggle advice during the computer's turn

- **WHEN** the owner changes the advice setting while the computer is to move
- **THEN** Stockfish plays the computer's move at the saved strength without requesting advice for the computer's side
- **AND** after the resulting reload, the player's turn uses the selected setting

##### Example: Enable advice while playing Black

- **GIVEN** the player chose Black and the computer is about to make White's opening move
- **WHEN** the player enables advice and Stockfish plays e4
- **THEN** the reloaded page requests advice for Black in the saved position after e4 and shows a legal Black recommendation upon success

#### Scenario: An earlier response arrives after hiding or changing position

- **WHEN** an outstanding suggestion returns after the player hides advice, leaves the position, or requests a newer suggestion
- **THEN** the old response does not update the recommendation, progress, or failure state on the page

#### Scenario: Keep independent advice choices per game

- **WHEN** the owner shows advice for one ongoing computer game, reloads it, and opens a second computer game with no saved preference
- **THEN** advice remains enabled for the first game and is hidden by default for the second

#### Scenario: Open an ongoing manual game

- **WHEN** the owner opens an ongoing manual game or saves a move in that game
- **THEN** the game page does not start live Stockfish analysis or display candidate moves


<!-- @trace
source: chess-replay-hints-and-rules
updated: 2026-12-17
code:
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/replay_board.html
  - apps/core/templates/core/chess_rules.html
  - apps/core/templates/core/home.html
  - apps/core/templates/core/partials/chess_rules_basics.html
  - apps/core/templates/core/partials/chess_rules_competition.html
  - apps/core/urls.py
tests:
  - apps/chess/test_computer_moves.py
  - apps/chess/test_game_detail.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_review_page.py
  - apps/core/test_chess_rules.py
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

Only the game owner with an active engine lease SHALL be able to analyze an ongoing control-both-sides game or an ongoing computer game on the player's turn. The page SHALL show analysis progress and a retry control on failure or engine unavailability. Manual moves SHALL remain available when the owner is allowed to move.

#### Scenario: Engine fails

- **WHEN** analysis times out or the engine exits in a control-both-sides game or on the player's turn in a computer game
- **THEN** the page reports failure, offers retry, does not present stale analysis, and continues to allow legal manual moves

#### Scenario: Another user requests analysis

- **WHEN** a user who does not own the game requests analysis
- **THEN** the request is denied without exposing the position or launching a search

#### Scenario: Direct analysis request during the computer turn

- **WHEN** the owner of an ongoing computer game requests analysis with an active lease while it is the computer's turn
- **THEN** the request is denied without returning a suggested move or starting an analysis search


<!-- @trace
source: fix-display-name-and-computer-analysis
updated: 2026-12-06
code:
  - staticfiles/chess/css/game_review.css
  - templates/account/display_name.html
  - apps/accounts/signup.py
  - apps/chess/review_views.py
  - apps/chess/gameplay.py
  - staticfiles/chess/js/game_detail.js.gz
  - apps/chess/templates/chess/partials/game_review.html
  - apps/accounts/display_names.py
  - apps/accounts/urls.py
  - staticfiles/chess/css/game_review.d48dcef8dd99.css.gz
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/templates/chess/room_list.html
  - apps/accounts/views.py
  - apps/chess/tasks.py
  - README.md
  - apps/chess/views.py
  - staticfiles/chess/js/game_review.a32ccea60a80.js.gz
  - apps/chess/review.py
  - staticfiles/chess/js/game_review.js
  - staticfiles/chess/js/game_review.js.gz
  - apps/chess/static/chess/js/game_detail.js
  - staticfiles/chess/js/game_review.a32ccea60a80.js
  - test_email_otp.py
  - config/celery.py
  - apps/chess/templates/chess/game_detail.html
  - apps/accounts/forms.py
  - apps/chess/static/chess/js/game_review.js
  - staticfiles/chess/css/game_review.css.gz
  - staticfiles/chess/css/game_review.d48dcef8dd99.css
  - staticfiles/chess/js/game_detail.b16b981da481.js
  - test_email_text.py
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/game_detail.js
  - staticfiles/chess/js/game_detail.b16b981da481.js.gz
tests:
  - apps/core/test_celery_bootstrap.py
  - apps/chess/test_computer_moves.py
  - apps/chess/test_review.py
  - apps/chess/test_review_views.py
  - apps/accounts/test_local_signup.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_review_worker.py
  - apps/chess/test_player_name_privacy.py
  - apps/chess/test_review_page.py
  - apps/chess/test_analysis.py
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