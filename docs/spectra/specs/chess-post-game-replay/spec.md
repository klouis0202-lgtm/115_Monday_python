# chess-post-game-replay Specification

## Purpose

Players replay their completed games from the saved move history and can jump from recorded or engine-identified events to the resulting position.

## Requirements

### Requirement: Owners can replay finished games in every mode

The owner SHALL be able to replay a finished game with valid recorded history from the owner's game page in every supported mode. The replay SHALL show the initial and final positions, provide step-by-step navigation in both directions, and identify the current move in standard chess notation. Replay SHALL preserve the recorded result and SHALL NOT depend on an engine analysis being ready or enabled. If the history is unavailable or invalid, the page SHALL indicate that it cannot replay the game.

#### Scenario: Open a finished game and step through its moves

- **WHEN** the owner opens a finished game with valid history and uses the replay controls
- **THEN** the board follows the recorded positions between the initial and final board, with the current move and result shown

#### Scenario: Review availability does not control replay

- **WHEN** an owner opens a finished game while engine analysis is pending, disabled, or unavailable
- **THEN** valid recorded moves can still be replayed and the recorded result remains visible

#### Scenario: Unavailable history

- **WHEN** the owner attempts to replay a record without usable move history
- **THEN** the system reports that replay is unavailable and shows the available game result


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
### Requirement: Finished games show a rules-based summary and event navigation

A finished game in each mode with valid recorded history SHALL show a rules-based summary and events derived from its saved moves and result independently of Stockfish. The analysis SHALL show the recorded outcome, any ending reason verified from the record, the move count for each side, and the ending material difference using fixed piece values. It SHALL identify capture, check, castling and promotion events and link each shown event to its resulting position. The material difference SHALL be labeled as material and SHALL NOT be presented as an engine evaluation. When the record does not establish a specific draw reason, the analysis SHALL display the recorded draw result.

#### Scenario: The rules-based summary identifies recorded events

- **WHEN** the owner opens the rules-based summary for a valid finished game in any mode
- **THEN** the summary shows the recorded outcome, verifiable ending, side move counts and ending material difference
- **AND** selecting a recorded move event opens its resulting position

##### Example: Fool's mate

- **GIVEN** a manual game ended after `1. f3 e5 2. g4 Qh4#` with recorded result `0-1`
- **WHEN** the owner opens its post-game analysis
- **THEN** analysis reports Black's checkmate, two moves for each side, equal material, and a checkmate link to the final position


#### Scenario: A replay opens at the selected event

- **WHEN** the owner follows a key-move link with a valid recorded move index
- **THEN** the replay shows the board and notation immediately after that move
- **AND** all replay controls continue to work from that position

#### Scenario: Invalid replay position

- **WHEN** an authorized owner requests a negative, malformed or out-of-range replay position
- **THEN** the replay opens at the initial position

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