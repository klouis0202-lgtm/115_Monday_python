# post-game-computer-review Specification

## Purpose

Help players understand how a completed game against Stockfish developed and which moves materially affected their position.

## Requirements

### Requirement: Review is available after computer play
The system SHALL offer a post-game review to the owner of a finished computer game. The recorded board and result SHALL remain available while review is pending or unavailable. The system SHALL restrict review access and generation to eligible games and their owners.

#### Scenario: Finished game opens while evaluation is pending

- **WHEN** the owner opens a finished computer game before its review is ready
- **THEN** the page shows the saved board and result and indicates that review is pending

#### Scenario: Review requested outside its scope

- **WHEN** a non-owner requests a review, or the owner requests one for an ongoing game or a game in another mode
- **THEN** the system exposes no review and starts no review work


<!-- @trace
source: post-game-computer-review
updated: 2026-12-06
code:
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/models.py
  - staticfiles/chess/css/game_review.css.gz
  - apps/chess/review_views.py
  - apps/chess/review_moments.py
  - apps/chess/review_store.py
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/urls.py
  - apps/chess/views.py
  - config/settings/base.py
  - staticfiles/chess/css/game_review.ea0316f45209.css.gz
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/migrations/0013_game_review.py
  - staticfiles/chess/js/game_review.358a55d5d927.js.gz
  - staticfiles/chess/css/game_review.css
  - staticfiles/chess/js/game_review.js.gz
  - README.md
  - apps/chess/review.py
  - staticfiles/chess/css/game_review.ea0316f45209.css
  - staticfiles/chess/js/game_review.js
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/game_review.358a55d5d927.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/engine.py
  - apps/chess/tasks.py
tests:
  - apps/chess/test_review_moments.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - apps/chess/test_review.py
  - apps/chess/test_review_store.py
  - apps/chess/test_review_views.py
-->

---
### Requirement: Timeline plots evaluations from the player's side
The system SHALL provide an ordered timeline from the starting position through both sides' actual moves. Positive numeric evaluations favor the player and negative evaluations favor the computer. The system SHALL preserve mate direction and distance separately from centipawn values and distinguish a predicted mate from a recorded ending.

#### Scenario: Player is Black

- **WHEN** the engine reports a White-perspective score of +120 centipawns after a move in a game where the player is Black
- **THEN** that position appears at -120 centipawns in the player's timeline

#### Scenario: Timeline includes both sides

- **WHEN** a replayable game is analyzed from its recorded starting position
- **THEN** the timeline contains the starting position and one position for each actual move in order, including computer moves

##### Example: White opens and Black replies

- **GIVEN** the first recorded moves are `1. e4 e5`
- **WHEN** the replay positions are ordered for the chart
- **THEN** index 0 is the start, index 1 follows White's `e4`, and index 2 follows Black's `e5`

#### Scenario: Mate prediction and checkmate

- **WHEN** the engine evaluates a nonterminal position as a forced mate and the game later ends in checkmate
- **THEN** the earlier position carries the predicted mate direction and distance, while the last position records the actual winner and ending

##### Example: The player is predicted to be mated

- **GIVEN** Stockfish reports a mate in two for the computer in a nonterminal position
- **WHEN** the computer later plays checkmate in the recorded game
- **THEN** the earlier point says the engine found mate in two for the computer and the final point records the computer's actual win by checkmate

#### Scenario: Draw claim without an added move

- **WHEN** the recorded result is a claimed draw and the last position has an engine evaluation
- **THEN** the review displays the draw result and retains the actual last position's evaluation without adding a move


<!-- @trace
source: post-game-computer-review
updated: 2026-12-06
code:
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/models.py
  - staticfiles/chess/css/game_review.css.gz
  - apps/chess/review_views.py
  - apps/chess/review_moments.py
  - apps/chess/review_store.py
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/urls.py
  - apps/chess/views.py
  - config/settings/base.py
  - staticfiles/chess/css/game_review.ea0316f45209.css.gz
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/migrations/0013_game_review.py
  - staticfiles/chess/js/game_review.358a55d5d927.js.gz
  - staticfiles/chess/css/game_review.css
  - staticfiles/chess/js/game_review.js.gz
  - README.md
  - apps/chess/review.py
  - staticfiles/chess/css/game_review.ea0316f45209.css
  - staticfiles/chess/js/game_review.js
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/game_review.358a55d5d927.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/engine.py
  - apps/chess/tasks.py
tests:
  - apps/chess/test_review_moments.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - apps/chess/test_review.py
  - apps/chess/test_review_store.py
  - apps/chess/test_review_views.py
-->

---
### Requirement: Only key moves receive markers and explanations
The system SHALL select the player's analysis-supported major blunders and other moves by either side with evidence of a material shift, an opportunity converted, a consequential defense, or a decisive recorded outcome. It SHALL use the same selected moves for chart markers and the list beneath the chart. Each entry SHALL give the actual move number, side, SAN and an explanation of its impact, distinguishing recorded events from engine assessments. The system SHALL generate move explanations only for selected moves.

#### Scenario: Computer move creates an opportunity

- **WHEN** a material change first appears after a computer move and the player's following move has no independent evidence of a key decision
- **THEN** the review attributes the turn to the computer move and does not flag the player's reply for that same shift

##### Example: The evaluation rises before the player replies

- **GIVEN** the player is White and the position changes from even to a forced mate for White after Black's eighteenth move
- **WHEN** the following White move has no separate evidence supporting selection
- **THEN** the opportunity is attributed to `18...` in the chart and list

#### Scenario: Key defense preserves the evaluation

- **WHEN** the actual player move preserves the position and a matched search establishes it as the only defense among the plausible replies examined that avoids material deterioration
- **THEN** the review selects the actual defense despite little change on the timeline and identifies the worsening continuations as engine assessments

#### Scenario: Ordinary moves remain part of the curve

- **WHEN** the game contains selected and ordinary moves
- **THEN** the timeline includes both, while the chart markers and the list contain the same selected moves and ordinary moves have no generated explanations


<!-- @trace
source: post-game-computer-review
updated: 2026-12-06
code:
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/models.py
  - staticfiles/chess/css/game_review.css.gz
  - apps/chess/review_views.py
  - apps/chess/review_moments.py
  - apps/chess/review_store.py
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/urls.py
  - apps/chess/views.py
  - config/settings/base.py
  - staticfiles/chess/css/game_review.ea0316f45209.css.gz
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/migrations/0013_game_review.py
  - staticfiles/chess/js/game_review.358a55d5d927.js.gz
  - staticfiles/chess/css/game_review.css
  - staticfiles/chess/js/game_review.js.gz
  - README.md
  - apps/chess/review.py
  - staticfiles/chess/css/game_review.ea0316f45209.css
  - staticfiles/chess/js/game_review.js
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/game_review.358a55d5d927.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/engine.py
  - apps/chess/tasks.py
tests:
  - apps/chess/test_review_moments.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - apps/chess/test_review.py
  - apps/chess/test_review_store.py
  - apps/chess/test_review_views.py
-->

---
### Requirement: Incomplete analysis remains distinguishable and retryable
The system SHALL preserve the verified result during failure. With a valid replay, unavailable evaluations SHALL appear as gaps, and a gap SHALL NOT be used as evidence for score-based classification. The system SHALL expose a retry for recoverable analysis failures and reuse valid existing work for the same history and settings.

#### Scenario: One evaluation is unavailable

- **WHEN** a valid replay contains an unevaluated position between evaluated positions
- **THEN** the chart breaks at the missing position and the system makes no score-change claim that depends on it

##### Example: The engine misses an interior position

- **GIVEN** evaluations of +30 centipawns at index 8, no result at index 9, and -90 centipawns at index 10
- **WHEN** the timeline and key moves are produced
- **THEN** the line breaks at index 9 and the difference between indices 8 and 10 is attributed to neither move

#### Scenario: Retry after an engine interruption

- **WHEN** the owner retries an interrupted review with unchanged history and analysis settings
- **THEN** usable evaluations remain available and pending work resumes

##### Example: Retry continues a partially analyzed game

- **GIVEN** indices 0 through 8 are stored when an engine failure leaves index 9 missing
- **WHEN** the owner retries the same review
- **THEN** positions 0 through 8 remain available and the analysis includes the missing position at index 9

#### Scenario: Recorded history cannot be verified

- **WHEN** the recorded history cannot be legally replayed or does not match the saved final position
- **THEN** the system reports that review is unavailable and still shows the recorded game result

<!-- @trace
source: post-game-computer-review
updated: 2026-12-06
code:
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/models.py
  - staticfiles/chess/css/game_review.css.gz
  - apps/chess/review_views.py
  - apps/chess/review_moments.py
  - apps/chess/review_store.py
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/urls.py
  - apps/chess/views.py
  - config/settings/base.py
  - staticfiles/chess/css/game_review.ea0316f45209.css.gz
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/migrations/0013_game_review.py
  - staticfiles/chess/js/game_review.358a55d5d927.js.gz
  - staticfiles/chess/css/game_review.css
  - staticfiles/chess/js/game_review.js.gz
  - README.md
  - apps/chess/review.py
  - staticfiles/chess/css/game_review.ea0316f45209.css
  - staticfiles/chess/js/game_review.js
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/game_review.358a55d5d927.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/engine.py
  - apps/chess/tasks.py
tests:
  - apps/chess/test_review_moments.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - apps/chess/test_review.py
  - apps/chess/test_review_store.py
  - apps/chess/test_review_views.py
-->