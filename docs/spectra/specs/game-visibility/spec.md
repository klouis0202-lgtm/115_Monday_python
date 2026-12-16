# game-visibility Specification

## Purpose

Let a game owner remove one game from player-facing access while retaining its stored record and analysis.

## Requirements

### Requirement: Owners can delete individual games from player access

The room owner SHALL be able to delete an individual ongoing, finished, or legacy game from the room's game list. Before sending the request, the interface SHALL request confirmation and display the selected game name and the loss of access to the game and its shares. The server SHALL require an authenticated, CSRF-protected POST and recheck ownership. The operation SHALL persist access revocation while retaining the game, recorded moves, result, saved analysis, and share associations.

#### Scenario: Cancel a game deletion

- **WHEN** the owner cancels confirmation for a selected game
- **THEN** the interface sends no deletion request and the game remains accessible

#### Scenario: Delete a game and retry the same request

- **WHEN** the owner confirms deletion of one game and later repeats that request
- **THEN** the owner is returned to the room after each successful request
- **AND** the first revocation remains in effect and the database retains the game's record and related data
- **AND** other games in the room retain their availability

#### Scenario: Reject an unauthorized deletion

- **WHEN** a signed-in non-owner submits the deletion POST for an existing game, or the owner submits the POST without a valid CSRF token
- **THEN** the first request returns 404 and the second returns 403
- **AND** neither request modifies the game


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
### Requirement: Deleted games are absent from player discovery and direct access

After deletion, the system SHALL exclude the game from the room game list and its name and code search, including when the room page is rendered after an invalid game-creation submission. The system SHALL return 404 to authenticated requests for the deleted game's private detail, replay, gameplay, engine, review, or share-creation endpoints. A concurrent player-initiated write SHALL respect the committed deletion state.

#### Scenario: A deleted game cannot be found by name or code

- **GIVEN** a room contains a deleted game named King's Gambit with code KG123 and an accessible game named King's Indian
- **WHEN** the owner opens the room, searches by full or partial game name or code, or submits an invalid game-creation form
- **THEN** King's Gambit does not appear in any of these responses
- **AND** King's Indian remains visible when it matches the active search

#### Scenario: Old private links and requests are denied

- **GIVEN** the owner saved links or request details for a game before deleting it
- **WHEN** the owner sends a correctly formed request to its detail, replay, move, draw, engine, review, or share-creation endpoint after deletion
- **THEN** each endpoint returns 404 without disclosing game data or starting a new player-initiated operation

#### Scenario: A concurrent write reaches the game after deletion commits

- **WHEN** a player request reaches its game write after the game's deletion commits
- **THEN** the request cannot save a move, claim a draw, start a review, or create an active share for that game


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
### Requirement: Game lists filter by date and show timestamps

The room game list SHALL support an optional game date filter across all modes and legacy records and SHALL combine it with the existing name or code search. The list SHALL show each result's recorded game date and local creation date and time before entry.

#### Scenario: Search the same date across game modes

- **GIVEN** manual, both-sides, and computer games exist on the selected date and other games exist on another date
- **WHEN** the owner searches by the selected date
- **THEN** matching games in each mode display their recorded date and local creation date and time
- **AND** an additional keyword narrows the results without bypassing the date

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