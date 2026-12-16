# blind-chess-challenges Specification

## Purpose

Give players five board positions in which to choose a move without engine hints, then review persistent Stockfish-backed feedback. Support immediate solo settlement and scheduled multiplayer results.

## Requirements

### Requirement: The server selects five positions from site-wide finished games

The server's candidate pool SHALL include every finished game stored by the backend, regardless of owner, privacy, group, share status, or the player's game history. The system SHALL select exactly five distinct nonterminal positions with at least two legal moves, verified game history, and sufficient Stockfish evidence. It SHALL reconstruct each position immediately before the move being tested, including the reply after a key opposing move when the reply is being tested. An authenticated player with no finished games SHALL be able to start a solo challenge and host a group challenge in a group they are eligible to use.

#### Scenario: A new player receives positions from private and group games

- **GIVEN** a player has no saved games and the server has sufficient eligible positions in finished games belonging to other users, including private and group games
- **WHEN** the player starts a solo challenge or opens a challenge in an eligible group
- **THEN** the server can select positions from those games and opens the challenge with exactly five distinct positions
- **AND** the player's own game history is not a prerequisite

#### Scenario: Replay index identifies the position before the tested move

- **WHEN** the selected move is the seventh recorded move
- **THEN** the question shows the board after six recorded moves and asks the side that made the seventh move to play

##### Example: White to move after Black's third move

- **GIVEN** the record starts with 1. e4 e5 2. Nf3 Nc6 3. Bb5 a6
- **WHEN** the tested move is White's fourth move
- **THEN** the question starts with the black pawn on a6 and White to move

#### Scenario: Fewer than five positions qualify

- **WHEN** the site-wide eligible pool contains fewer than five distinct ready positions
- **THEN** the system shows that the question pool is being prepared, evaluates further eligible candidates in the background where available, and does not open a partial session

##### Example: Four ready positions

- **GIVEN** four distinct positions are ready and one additional candidate is awaiting evidence
- **WHEN** the player starts a challenge
- **THEN** the pool shows as being prepared until the fifth position qualifies


<!-- @trace
source: blind-chess-challenges
updated: 2026-12-16
code:
  - apps/chess/challenge_analysis.py
  - apps/chess/challenge_pool.py
  - apps/chess/challenge_results.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/engine.py
  - apps/chess/migrations/0025_blind_chess_challenges.py
  - apps/chess/migrations/0026_challenge_pool_positions.py
  - apps/chess/migrations/0027_room_trial_association.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/challenge.css
  - apps/chess/static/chess/js/challenge.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/partials/room_sections.html
  - apps/chess/templates/chess/partials/trial_invitation.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trial_create.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/urls.py
  - apps/core/templates/core/partials/workspace_header.html
  - config/settings/base.py
  - config/settings/classroom.py
tests:
  - apps/chess/test_challenge_analysis.py
  - apps/chess/test_challenge_answers.py
  - apps/chess/test_challenge_group_results.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_models.py
  - apps/chess/test_challenge_pool.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_reveal.py
  - apps/chess/test_challenge_scoring.py
  - apps/chess/test_challenge_start.py
  - apps/chess/test_challenge_ui.cjs
  - apps/chess/test_room_trials.py
-->

---
### Requirement: The player submits one move per position without hints

The system SHALL show the position and the side to move. The server SHALL validate the confirmed move against its stored history and accept at most one move per player and question. Before reveal, all challenge responses SHALL withhold recommendations, evaluations, engine lines, scores, and other players' submissions, including from the host. At every stage, challenge responses SHALL withhold source game identifiers, links, game history, recorded continuations, source participant identities, and source room or group details. Access to the original game and group shares SHALL continue to use the existing authorization rules.

#### Scenario: Invalid and repeated moves leave the submission consistent

- **WHEN** a player attempts an illegal move, then submits a legal move, then retries the same submission or sends a different move for that question
- **THEN** the illegal move consumes no answer, the first legal move is recorded once, the identical retry returns the recorded submission, and the different move is refused

#### Scenario: A host or participant opens a challenge before reveal

- **WHEN** a host or participant loads or submits an answer while reveal is locked
- **THEN** the page and response data expose the board, side to move, and their own progress without the engine evidence or scores
- **AND** response data does not identify or link to the original game


<!-- @trace
source: blind-chess-challenges
updated: 2026-12-16
code:
  - apps/chess/challenge_analysis.py
  - apps/chess/challenge_pool.py
  - apps/chess/challenge_results.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/engine.py
  - apps/chess/migrations/0025_blind_chess_challenges.py
  - apps/chess/migrations/0026_challenge_pool_positions.py
  - apps/chess/migrations/0027_room_trial_association.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/challenge.css
  - apps/chess/static/chess/js/challenge.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/partials/room_sections.html
  - apps/chess/templates/chess/partials/trial_invitation.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trial_create.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/urls.py
  - apps/core/templates/core/partials/workspace_header.html
  - config/settings/base.py
  - config/settings/classroom.py
tests:
  - apps/chess/test_challenge_analysis.py
  - apps/chess/test_challenge_answers.py
  - apps/chess/test_challenge_group_results.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_models.py
  - apps/chess/test_challenge_pool.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_reveal.py
  - apps/chess/test_challenge_scoring.py
  - apps/chess/test_challenge_start.py
  - apps/chess/test_challenge_ui.cjs
  - apps/chess/test_room_trials.py
-->

---
### Requirement: Stockfish evidence supports comparable scores and playable explanations

The system SHALL score each answered question against a versioned Stockfish baseline from the side-to-move perspective and award full, partial, or zero credit. It SHALL support full credit for near-best moves under the versioned numerical threshold, handle forced mate separately, and award full credit for equivalent forced wins by mate. Results SHALL show the submitted and recommended moves, available engine continuations playable on the board, and a Traditional Chinese explanation supported by those moves. Background scoring SHALL reuse valid compatible position and move analyses and preserve submissions while pending work is retried.

#### Scenario: Near-best and forced-mate answers are graded appropriately

- **WHEN** a player's move is within the full-credit threshold of the recommended numerical evaluation, immediately checkmates, or preserves a forced win by mate
- **THEN** it receives full credit
- **AND** if the player instead allows an avoidable forced mate against their side, the answer receives zero credit

##### Example: Two equivalent forced wins

- **GIVEN** the recommended move forces mate in two from the player's side
- **WHEN** the submitted move forces mate in three
- **THEN** the answer receives full credit and its continuation shows the different mate distance

#### Scenario: Both players choose the same move for the same position

- **WHEN** two submissions use the same verified position, history, move, and analysis settings
- **THEN** one compatible result supplies both scores and the same engine evidence without duplicate engine searches for that result

#### Scenario: A completed challenge is reopened later

- **WHEN** the player reopens a revealed challenge after a source game is deleted or the engine version changes
- **THEN** the five saved positions, their recorded answers or unanswered markers, recommendations, explanations and available scores are shown from the challenge record


<!-- @trace
source: blind-chess-challenges
updated: 2026-12-16
code:
  - apps/chess/challenge_analysis.py
  - apps/chess/challenge_pool.py
  - apps/chess/challenge_results.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/engine.py
  - apps/chess/migrations/0025_blind_chess_challenges.py
  - apps/chess/migrations/0026_challenge_pool_positions.py
  - apps/chess/migrations/0027_room_trial_association.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/challenge.css
  - apps/chess/static/chess/js/challenge.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/partials/room_sections.html
  - apps/chess/templates/chess/partials/trial_invitation.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trial_create.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/urls.py
  - apps/core/templates/core/partials/workspace_header.html
  - config/settings/base.py
  - config/settings/classroom.py
tests:
  - apps/chess/test_challenge_analysis.py
  - apps/chess/test_challenge_answers.py
  - apps/chess/test_challenge_group_results.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_models.py
  - apps/chess/test_challenge_pool.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_reveal.py
  - apps/chess/test_challenge_scoring.py
  - apps/chess/test_challenge_start.py
  - apps/chess/test_challenge_ui.cjs
  - apps/chess/test_room_trials.py
-->

---
### Requirement: Solo reveal begins after five accepted answers

The system SHALL begin solo reveal after the fifth valid confirmed move. If scoring is pending, it SHALL show that the answers are saved and scoring is in progress, and present the five scored results and total when all scores are ready. Reopening an in-progress solo challenge SHALL preserve the player's progress.

#### Scenario: The last move is accepted while scoring is pending

- **WHEN** a solo player confirms the fifth legal move and at least one required score is not ready
- **THEN** the session enters settlement, retains all answers, and displays scoring in progress
- **AND** reopening after scoring completes shows the five scored results and total


<!-- @trace
source: blind-chess-challenges
updated: 2026-12-16
code:
  - apps/chess/challenge_analysis.py
  - apps/chess/challenge_pool.py
  - apps/chess/challenge_results.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/engine.py
  - apps/chess/migrations/0025_blind_chess_challenges.py
  - apps/chess/migrations/0026_challenge_pool_positions.py
  - apps/chess/migrations/0027_room_trial_association.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/challenge.css
  - apps/chess/static/chess/js/challenge.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/partials/room_sections.html
  - apps/chess/templates/chess/partials/trial_invitation.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trial_create.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/urls.py
  - apps/core/templates/core/partials/workspace_header.html
  - config/settings/base.py
  - config/settings/classroom.py
tests:
  - apps/chess/test_challenge_analysis.py
  - apps/chess/test_challenge_answers.py
  - apps/chess/test_challenge_group_results.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_models.py
  - apps/chess/test_challenge_pool.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_reveal.py
  - apps/chess/test_challenge_scoring.py
  - apps/chess/test_challenge_start.py
  - apps/chess/test_challenge_ui.cjs
  - apps/chess/test_room_trials.py
-->

---
### Requirement: Multiplayer uses one fixed set and a scheduled reveal

A group challenge host SHALL set a future reveal date and time shown with its time zone. The system SHALL give authorized participants, including the host if participating, the same five questions in the same order and close submissions at the scheduled reveal instant using server time. It SHALL recheck group eligibility for current room and leaderboard access. At or after reveal, the system SHALL expose the prepared solutions and the player's own results, and publish the leaderboard only once every participant with five answers has a completed score. Players with incomplete attempts SHALL be marked incomplete and excluded from ranking. Players with equal totals SHALL share a rank, with subsequent ranks accounting for the number of higher-scoring players.

#### Scenario: A request arrives on the reveal boundary

- **WHEN** the server checks a new submission at or after the scheduled reveal instant
- **THEN** the new submission is refused and the prepared solutions become available to eligible viewers

##### Example: A 19:00 cutoff in Taipei

- **GIVEN** the host schedules reveal on December 20 at 19:00 in Taipei
- **WHEN** the server checks a legal first submission at 18:59:59 local time
- **THEN** the submission is accepted
- **AND** a new submission checked at 19:00:00 local time is refused

#### Scenario: Scoring is still running at the scheduled reveal

- **WHEN** the reveal instant arrives and at least one ranked participant is awaiting a score
- **THEN** the prepared solutions are visible and the leaderboard shows scoring in progress
- **AND** no provisional totals or ranks for other players are published

#### Scenario: Complete participants tie and another participant is incomplete

- **WHEN** the final scores are ready and two players share the highest total, one completed player scores lower, and another answered fewer than five questions
- **THEN** the ranked positions are 1, 1, and 3
- **AND** the incomplete player's own history shows their submitted moves and incomplete status without a rank

#### Scenario: A player without current group eligibility requests the room

- **WHEN** a nonmember or removed member requests the current challenge room or leaderboard
- **THEN** the request returns no room data or leaderboard
- **AND** a participant's private history can still show their own retained result after reveal without room or leaderboard access


<!-- @trace
source: blind-chess-challenges
updated: 2026-12-16
code:
  - apps/chess/challenge_analysis.py
  - apps/chess/challenge_pool.py
  - apps/chess/challenge_results.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/engine.py
  - apps/chess/migrations/0025_blind_chess_challenges.py
  - apps/chess/migrations/0026_challenge_pool_positions.py
  - apps/chess/migrations/0027_room_trial_association.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/challenge.css
  - apps/chess/static/chess/js/challenge.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/partials/room_sections.html
  - apps/chess/templates/chess/partials/trial_invitation.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trial_create.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/urls.py
  - apps/core/templates/core/partials/workspace_header.html
  - config/settings/base.py
  - config/settings/classroom.py
tests:
  - apps/chess/test_challenge_analysis.py
  - apps/chess/test_challenge_answers.py
  - apps/chess/test_challenge_group_results.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_models.py
  - apps/chess/test_challenge_pool.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_reveal.py
  - apps/chess/test_challenge_scoring.py
  - apps/chess/test_challenge_start.py
  - apps/chess/test_challenge_ui.cjs
  - apps/chess/test_room_trials.py
-->

---
### Requirement: Oracle Trials use a separate room section and creation screen

The player-facing name of the mode SHALL be 神諭試煉. An analysis room SHALL provide separate destinations for 對局 and 神諭試煉. The game destination SHALL retain its existing creation form and game list. The trials destination SHALL list only the room owner's trials created in that room and link to a dedicated trial creation screen. Trial creation screens SHALL display the single sentence “這次神將保持沉默 你準備好接受真正的挑戰了嗎?”. Existing standalone and group trial access SHALL continue to work.

#### Scenario: Switch between games and trials within a room

- **WHEN** a room owner switches from the games destination to the trials destination
- **THEN** only that room's trials are listed and the dedicated trial creation screen is reachable
- **AND** switching back shows the existing game creation form and game list

#### Scenario: Start or resume a trial from a room

- **WHEN** the owner opens the dedicated creation screen and starts a trial
- **THEN** the trial is created or resumed for that room without replacing a trial from another room or from the standalone entry
- **AND** another player cannot list or create trials in that room

<!-- @trace
source: blind-chess-challenges
updated: 2026-12-16
code:
  - apps/chess/challenge_analysis.py
  - apps/chess/challenge_pool.py
  - apps/chess/challenge_results.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/engine.py
  - apps/chess/migrations/0025_blind_chess_challenges.py
  - apps/chess/migrations/0026_challenge_pool_positions.py
  - apps/chess/migrations/0027_room_trial_association.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/challenge.css
  - apps/chess/static/chess/js/challenge.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/partials/room_sections.html
  - apps/chess/templates/chess/partials/trial_invitation.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trial_create.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/urls.py
  - apps/core/templates/core/partials/workspace_header.html
  - config/settings/base.py
  - config/settings/classroom.py
tests:
  - apps/chess/test_challenge_analysis.py
  - apps/chess/test_challenge_answers.py
  - apps/chess/test_challenge_group_results.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_models.py
  - apps/chess/test_challenge_pool.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_reveal.py
  - apps/chess/test_challenge_scoring.py
  - apps/chess/test_challenge_start.py
  - apps/chess/test_challenge_ui.cjs
  - apps/chess/test_room_trials.py
-->

---
### Requirement: Oracle Trial lists filter by creation date and show timestamps

Room, personal history, and group Oracle Trial lists SHALL provide a creation date filter based on Asia/Taipei. The filter SHALL be applied before the list limit. Each listed trial SHALL show its local creation date and time before opening. Group lists SHALL continue showing the reveal deadline.

#### Scenario: Find a trial on its Taipei creation date

- **GIVEN** a trial is created at 16:30 UTC on December 15
- **WHEN** an authorized user selects December 16
- **THEN** the trial appears with a creation time of 00:30 in Taipei
- **AND** filtering by December 15 excludes that trial


<!-- @trace
source: shared-replay-events-and-game-visibility
updated: 2026-12-16
code:
  - apps/chess/challenge_views.py
  - apps/chess/forms.py
  - apps/chess/gameplay.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0028_revoke_record_access.py
  - apps/chess/models.py
  - apps/chess/replay_views.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/room_delete.js
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/confirm_record_delete.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/date_filter_field.html
  - apps/chess/templates/chess/partials/trial_created_at.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_record_access.py
  - apps/chess/test_room_list.cjs
-->

---
### Requirement: Oracle Trial hosts can permanently delete their trials

An eligible host SHALL be able to permanently delete a solo or group trial via a CSRF-protected POST after viewing the trial name and deletion consequences. This SHALL remove its questions and answers, including stored scores. It SHALL preserve source games and shared analysis resources. The deletion flow SHALL reject non-hosts and SHALL enforce room or group access where applicable.

#### Scenario: Host permanently deletes a trial

- **WHEN** the host confirms deletion of a trial with saved answers
- **THEN** the trial, questions, and answers are removed from storage
- **AND** the trial disappears from lists and its existing play, answer, and history URLs return 404
- **AND** other trials and source games remain available

#### Scenario: A participant cannot delete the host's trial

- **WHEN** an authorized participant who is not the host attempts to delete the trial
- **THEN** the response is 404 and the trial remains available

<!-- @trace
source: shared-replay-events-and-game-visibility
updated: 2026-12-16
code:
  - apps/chess/challenge_views.py
  - apps/chess/forms.py
  - apps/chess/gameplay.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0028_revoke_record_access.py
  - apps/chess/models.py
  - apps/chess/replay_views.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/room_delete.js
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_home.html
  - apps/chess/templates/chess/confirm_record_delete.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/date_filter_field.html
  - apps/chess/templates/chess/partials/trial_created_at.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_trials.html
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_record_access.py
  - apps/chess/test_room_list.cjs
-->