# post-game-computer-review Specification

## Purpose

Help players understand how a completed game against Stockfish developed and which moves materially affected their position.

## Requirements

### Requirement: Review is available after computer play

When game review is enabled, the system SHALL offer a post-game review dialog to the owner of a finished control-both-sides, computer, or manual game. The dialog SHALL open automatically when a successful player move, computer move, or draw claim just ended the game. If that move shows a checkmate notification, the dialog SHALL open automatically after the notification closes. The first visit to that finished game in the current tab SHALL open the dialog even when the page did not receive the terminal action response. The system SHALL provide a way to dismiss and reopen the dialog. Reloading an already viewed finished game SHALL leave the dialog closed. The recorded board and result SHALL remain available while review is pending or unavailable. Finished manual games SHALL use the existing asynchronous Stockfish workflow with White-perspective scores and key-move criteria applied to both sides. Finishing by a move or a valid draw claim SHALL enqueue analysis once when enabled, and an owner opening an older finished manual game SHALL be able to start missing analysis. Only the owner of an eligible game SHALL be able to access the private review endpoint or request analysis generation. An administrator or approved member of a group SHALL be able to read existing matching review data for a game through an active share to that group. The shared review endpoint SHALL be read-only and SHALL NOT generate or retry analysis. When matching review data is unavailable, the shared page SHALL report its status and preserve access to valid recorded positions.

#### Scenario: Finished game opens while evaluation is pending

- **WHEN** the owner opens a finished computer game before its review is ready
- **THEN** the page shows the saved board and result and indicates that review is pending

#### Scenario: A completed game opens its review automatically

- **WHEN** a successful player move, computer move, or draw claim changes an active game in any supported mode to finished
- **THEN** the game page automatically opens the review dialog and shows the review's current status or the available trend chart
- **AND** when a checkmate notification is shown, it closes before the review dialog opens

##### Example: Endings that open the dialog

| Successful final action | Official result | Dialog |
| --- | --- | --- |
| Owner delivers White checkmate in control-both-sides mode | `1-0` | Opens once after the checkmate notification closes |
| Black computer delivers checkmate in computer mode | `0-1` | Opens once after the checkmate notification closes |
| Owner claims a valid threefold repetition in either mode | `1/2-1/2` | Opens once with no extra recorded move |

#### Scenario: First visit to a finished game recovers a missed transition

- **WHEN** the owner first opens a finished game in the current tab without having received its terminal action response
- **THEN** the review dialog opens with the current review status or trend chart, and reloading the page after dismissing the dialog leaves it closed

#### Scenario: Review finishes while the dialog is open

- **GIVEN** the dialog is open while the review is still processing
- **WHEN** the review becomes available
- **THEN** the dialog shows the trend chart from the starting position through both sides' recorded moves without requiring another click

#### Scenario: Review dialog can be dismissed and reopened

- **WHEN** the owner dismisses the review dialog or returns to a previously finished computer game
- **THEN** the saved board and official result are accessible and the owner can open the review dialog again from the game page

#### Scenario: Review requested outside its scope

- **WHEN** a non-owner requests the private review endpoint, or the owner requests one for an ongoing or legacy game
- **THEN** the system exposes no review and starts no review work

#### Scenario: Read existing analysis through a valid share

- **GIVEN** an eligible finished game has saved analysis and an active share in the viewer's group
- **WHEN** an approved member requests analysis through the shared page
- **THEN** the member sees the matching saved trend and key moves when present
- **AND** the request does not create, change, or queue analysis

#### Scenario: Shared analysis is not ready

- **WHEN** a member opens a valid share whose matching analysis is missing, pending, disabled, or failed
- **THEN** the group share shows the analysis status and permits replay of the valid recorded moves
- **AND** the member cannot start or retry analysis


#### Scenario: A finished manual game receives Stockfish analysis

- **WHEN** an owner finishes a manual game or opens one with missing analysis while review is enabled
- **THEN** the existing background workflow produces and reuses saved White-perspective scores and key moves
- **AND** pending or failed analysis does not block replay

#### Scenario: All modes link key moves to replay positions

- **WHEN** the owner selects a key move from the Stockfish analysis list in any supported mode
- **THEN** the link opens the owner's replay at the position immediately after the selected move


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
### Requirement: Timeline plots evaluations from the player's side

The system SHALL provide an ordered timeline from the starting position through both sides' actual moves. In computer mode, positive numeric evaluations SHALL favor the player and negative evaluations SHALL favor the computer. In control-both-sides mode, positive numeric evaluations SHALL favor White and negative evaluations SHALL favor Black. The chart legend and mate and terminal labels SHALL identify the sides according to the mode, independently of the board orientation. The system SHALL preserve mate direction and distance separately from centipawn values and distinguish a predicted mate from a recorded ending.

#### Scenario: Player is Black

- **WHEN** the engine reports a White-perspective score of +120 centipawns after a move in a computer game where the player is Black
- **THEN** that position appears at -120 centipawns in the player's timeline

#### Scenario: Timeline includes both sides

- **WHEN** a replayable game is analyzed from its recorded starting position
- **THEN** the timeline contains the starting position and one position for each actual move in order, including computer moves in computer mode

##### Example: White opens and Black replies

- **GIVEN** the first recorded moves are `1. e4 e5`
- **WHEN** the replay positions are ordered for the chart
- **THEN** index 0 is the start, index 1 follows White's `e4`, and index 2 follows Black's `e5`

#### Scenario: Mate prediction and checkmate

- **WHEN** the engine evaluates a nonterminal position as a forced mate and the computer game later ends in checkmate
- **THEN** the earlier position carries the predicted mate direction and distance, while the last position records the actual winner and ending

##### Example: The player is predicted to be mated

- **GIVEN** Stockfish reports a mate in two for the computer in a nonterminal position
- **WHEN** the computer later plays checkmate in the recorded game
- **THEN** the earlier point says the engine found mate in two for the computer and the final point records the computer's actual win by checkmate

#### Scenario: Draw claim without an added move

- **WHEN** the recorded result is a claimed draw and the last position has an engine evaluation
- **THEN** the review displays the draw result and retains the actual last position's evaluation without adding a move

#### Scenario: Control-both-sides review keeps a White perspective

- **WHEN** an owner reviews a finished control-both-sides game
- **THEN** the chart labels positive scores as White's advantage and negative scores as Black's advantage, labels mate and wins by chess color, and keeps the same scores after a board flip

##### Example: White advantage followed by a Black win

- **GIVEN** a recorded position is evaluated as +120 centipawns from White's perspective and Black later delivers checkmate
- **WHEN** the owner opens the review with Black at the bottom of the board
- **THEN** the earlier point reads +120 for White and the final point records a Black win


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
### Requirement: Only key moves receive markers and explanations

In computer mode, the system SHALL select the player's analysis-supported major blunders and other moves by either side with evidence of a material shift, an opportunity converted, a consequential defense, or a decisive recorded outcome. In control-both-sides mode, the system SHALL apply the same engine-backed decision criteria to White and Black from the moving side's perspective and include moves that directly finish the game by checkmate or a board-determined draw. The chart SHALL keep its White perspective in control-both-sides mode, and the list and engine explanations SHALL identify sides as White and Black in that mode. In both modes, the system SHALL use the same selected moves for chart markers and the list beneath the chart. A marker SHALL link to the corresponding entry. Each entry SHALL give the actual move number, side, SAN and an explanation of its impact, distinguishing recorded events from engine assessments. The system SHALL generate move explanations only for selected moves. When the analysis completes with no selected moves, the list area SHALL state that no moves qualified.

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

#### Scenario: Opposite sides qualify under the same criteria

- **WHEN** a move by either side materially worsens that side's position and a matched search finds a materially better legal alternative
- **THEN** the review marks that side's move as a major blunder, links to its explanation, and continues plotting the chart from White's perspective

##### Example: Black blunders and the White score rises

- **GIVEN** the White-perspective evaluation rises from +20 to +240 centipawns after Black's move and the matched search confirms a materially better move for Black
- **WHEN** the control-both-sides review displays the decision
- **THEN** the chart rises and the linked list entry identifies Black's move and describes the alternative by chess color

#### Scenario: White and Black can each earn a positive classification

- **WHEN** a matched search establishes that a move in control-both-sides mode converts an opportunity or preserves the moving side's position against materially worse alternatives
- **THEN** the review credits the moving side with the corresponding classification whether that side is White or Black

#### Scenario: Recorded finishing moves are listed

- **WHEN** an actual move in control-both-sides mode delivers checkmate or causes a board-determined draw
- **THEN** the review lists and marks that move with the recorded outcome
- **AND** a draw claimed without a new move produces no extra key-move entry

#### Scenario: A completed game has no qualifying moves

- **WHEN** review finishes without qualifying moves
- **THEN** the chart remains visible, there are no key-move markers, and the list states that no moves qualified


<!-- @trace
source: both-sides-review-key-moves
updated: 2026-12-07
code:
  - apps/chess/tasks.py
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/review_store.py
  - apps/chess/models.py
  - apps/chess/migrations/0014_game_review_key_moves_complete.py
  - apps/chess/review_moments.py
  - apps/chess/review_views.py
tests:
  - apps/chess/test_review_views.py
  - apps/chess/test_review_store.py
  - apps/chess/test_review_moments.py
  - apps/chess/test_review_worker.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_review_page.py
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

---
### Requirement: Existing control-both-sides reviews gain key moves on demand

When the owner requests review for a finished control-both-sides game whose saved review has only timeline analysis, the system SHALL retain usable timeline evaluations for the same game history and engine settings and queue the missing key-move analysis through the normal review workflow. The system SHALL distinguish a completed empty key-move result from analysis that still needs to run.

#### Scenario: A prior timeline-only review is opened

- **WHEN** an owner opens review for a finished control-both-sides game with a completed timeline-only review
- **THEN** the existing timeline is visible while the missing work runs, and concurrent requests start at most one active attempt for that review
- **AND** the dialog shows the finished key-move result when it becomes available

#### Scenario: Key-move completion survives repeated visits

- **WHEN** the owner reopens a review whose key-move analysis already completed with an empty list
- **THEN** the review uses the completed result and starts no additional analysis

<!-- @trace
source: both-sides-review-key-moves
updated: 2026-12-07
code:
  - apps/chess/tasks.py
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/review_store.py
  - apps/chess/models.py
  - apps/chess/migrations/0014_game_review_key_moves_complete.py
  - apps/chess/review_moments.py
  - apps/chess/review_views.py
tests:
  - apps/chess/test_review_views.py
  - apps/chess/test_review_store.py
  - apps/chess/test_review_moments.py
  - apps/chess/test_review_worker.py
  - apps/chess/test_game_review.cjs
  - apps/chess/test_review_page.py
-->