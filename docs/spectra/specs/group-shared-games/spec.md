# group-shared-games Specification

## Purpose

Let players share an individual finished game inside a group so members can replay it and read its existing analysis.

## Requirements

### Requirement: Players share individual finished games

A group administrator or approved member SHALL be able to share a finished game they own with a group they administer or have joined. Each game and group pair SHALL have at most one active share. A game from a personal room SHALL be eligible for sharing. Sharing SHALL grant access only to the selected game through the group share.

#### Scenario: Share a game with a selected group

- **GIVEN** a player owns a finished game in a personal room and belongs to groups A and B
- **WHEN** the player shares it with group A and repeats the request
- **THEN** group A lists one share showing the game title, result, public sharer name, and share time
- **AND** group B lists the game only after the player separately shares it with group B

#### Scenario: Reject an ineligible share

- **WHEN** a player attempts to share an ongoing or legacy game, another player's game, or a game to a group they neither administer nor have approval to join
- **THEN** the request creates no share


<!-- @trace
source: group-shared-games
updated: 2026-12-16
code:
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0022_groupgameshare.py
  - apps/chess/models.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_review_page.py
-->

---
### Requirement: Members can replay active shares without editing

Group administrators and approved members SHALL be able to open an active share in their group and replay the recorded game from the initial position through its last move. They SHALL see the recorded result and the game's available saved analysis. Shared responses SHALL expose only data needed for the selected game and SHALL prevent use of the original room and owner-only game controls. The server SHALL recheck group eligibility and the active share on each shared list, replay and analysis request, and SHALL prevent caching of these responses.

#### Scenario: Replay a shared game

- **GIVEN** a finished game has a valid move history and an active share in the viewer's group
- **WHEN** an approved member opens the share and moves forward and backward through the recorded positions
- **THEN** the board follows the move order through the initial and final positions and shows the recorded result
- **AND** the viewer cannot make moves, start analysis, or open the original owner's room or private game

#### Scenario: Reject an unauthorized shared read

- **WHEN** a pending, rejected, removed, or unrelated player requests a shared list, replay, or analysis, or an approved member uses a share identifier from another group
- **THEN** the request returns no shared game data


<!-- @trace
source: group-shared-games
updated: 2026-12-16
code:
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0022_groupgameshare.py
  - apps/chess/models.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_review_page.py
-->

---
### Requirement: A share can be withdrawn independently

Only the sharer SHALL be able to withdraw an active share. Withdrawal SHALL remove the share from the group list and deny further requests to its replay and analysis URLs. Withdrawal SHALL preserve the original game, its analysis, and shares in other groups. Removing a member SHALL withdraw their shares in that group. Deleting the source game or target group SHALL remove the corresponding shares.

#### Scenario: Withdraw and share again

- **GIVEN** a game is shared in groups A and B
- **WHEN** the sharer withdraws it from group A and later shares it there again
- **THEN** the original group A URLs stop returning game data after withdrawal and stay invalid
- **AND** the new share appears at a new URL and the group B share stays available

#### Scenario: Membership or source ceases to exist

- **WHEN** a member is removed from a group, a shared game is deleted, or its target group is deleted
- **THEN** the affected shares are removed and their original URLs return no shared game data
- **AND** later approval of the removed player does not restore withdrawn shares

<!-- @trace
source: group-shared-games
updated: 2026-12-16
code:
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0022_groupgameshare.py
  - apps/chess/models.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/group_shared_games.html
  - apps/chess/templates/chess/partials/game_review.html
  - apps/chess/urls.py
  - apps/chess/views.py
tests:
  - apps/chess/test_game_review.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_group_shared_games.py
  - apps/chess/test_review_page.py
-->

---
### Requirement: Shared replay supports navigation by recorded move event

An authorized viewer of a shared game with valid recorded history SHALL be able to select recorded move events for captures, checks, checkmates, castling, and promotions using the same event labels and move notation as the owner replay. Selecting an event SHALL update the board and current move to the position immediately after the recorded move and mark the selected event as current. Event navigation SHALL work independently of engine review availability.

#### Scenario: Jump to a recorded capture while analysis is unavailable

- **GIVEN** a valid shared game includes a capture and no saved engine analysis is available
- **WHEN** an authorized viewer selects the capture event
- **THEN** the same page displays the board and notation immediately after the capture and indicates the current event
- **AND** the viewer can continue from that position using the normal replay controls

#### Scenario: Display a valid record without events

- **WHEN** an authorized viewer opens a shared game with valid history and no recorded move events
- **THEN** the page reports that no events were recorded and the normal replay controls remain available

#### Scenario: An invalid record has no event navigation

- **WHEN** an authorized viewer opens a shared game whose history cannot be reconstructed
- **THEN** the page reports that replay is unavailable and exposes no move-event controls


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
### Requirement: Game deletion revokes access through all group shares

Deleting the original game or its room from player access SHALL remove it from every group shared-game list and deny access to its group replay and review endpoints, including access via existing share identifiers.

#### Scenario: Source-game deletion invalidates multiple shares

- **GIVEN** a finished game is shared with groups A and B and an approved member has a direct replay and review link
- **WHEN** the game owner deletes the game from player access
- **THEN** both groups omit the game from their shared-game lists
- **AND** the existing replay and review links for both shares return 404 to otherwise authorized members
- **AND** other accessible shares in both groups remain listed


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
### Requirement: Shared game lists filter by game date

Group shared-game lists SHALL support an optional recorded game date filter before pagination and show both the game's recorded date and its local creation date and time before opening a share.

#### Scenario: Find shared games by game date

- **WHEN** a group member selects a date
- **THEN** only accessible games with that recorded date appear, with their local creation timestamps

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
### Requirement: Current members discuss each active shared game

The shared replay page SHALL provide a plain-text comment board with each comment's public author name and timestamp. Current members SHALL read and post only against an active share in their own group. Comment history SHALL belong to the individual share and SHALL be available independently of engine review. Revoking the source game or room, withdrawing the share or removing the member SHALL deny the applicable comment requests.

#### Scenario: One game is shared to two groups

- **WHEN** an approved member posts a comment on the share in group A
- **THEN** other current members of group A can read it on that share
- **AND** the separate share in group B does not display it

#### Scenario: An old share link loses access

- **WHEN** an otherwise authorized member tries to read or post comments after the share is withdrawn or the source becomes inaccessible
- **THEN** the request returns 404
- **AND** creating a new share starts a new conversation


<!-- @trace
source: group-conversations-and-invited-trials
updated: 2026-12-16
code:
  - apps/accounts/avatars.py
  - apps/accounts/email_backend.py
  - apps/accounts/views.py
  - apps/chess/apps.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/group_chat.py
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0029_group_chat_message.py
  - apps/chess/migrations/0030_group_chat_images.py
  - apps/chess/migrations/0031_group_game_comments.py
  - apps/chess/migrations/0032_oracle_twenty_point_scoring.py
  - apps/chess/migrations/0033_oracle_trial_invitations.py
  - apps/chess/migrations/0034_weekly_oracle_leaderboard.py
  - apps/chess/migrations/0035_oracle_trial_settled_at.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_comments.css
  - apps/chess/static/chess/js/group_chat.js
  - apps/chess/static/chess/js/group_comments.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/group_comments.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
  - apps/chess/templates/chess/weekly_oracle.html
  - apps/chess/trial_email.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/chess/weekly_oracle.py
  - apps/chess/weekly_oracle_views.py
  - apps/core/migrations/0002_group_chat_notifications.py
  - apps/core/migrations/0003_workspace_notification_retention.py
  - apps/core/models.py
  - apps/core/notifications.py
  - apps/core/static/core/css/workspace_notifications.css
  - apps/core/static/core/js/workspace_notifications.js
  - apps/core/tasks.py
  - apps/core/templates/core/workspace.html
  - apps/core/views.py
  - config/settings/base.py
tests:
  - apps/accounts/test_email_backend.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_result_display.py
  - apps/chess/test_group_chat.py
  - apps/chess/test_group_chat_client.cjs
  - apps/chess/test_group_comments.py
  - apps/chess/test_group_comments_client.cjs
  - apps/chess/test_oracle_scoring_v2.py
  - apps/chess/test_oracle_settlement.py
  - apps/chess/test_trial_email.py
  - apps/chess/test_weekly_oracle.py
  - apps/chess/test_weekly_oracle_publication.py
  - apps/core/test_workspace_notifications.cjs
  - apps/core/test_workspace_notifications.py
-->

---
### Requirement: Shared game comments show the author's avatar

The comment board SHALL display the current profile avatar beside an authorized comment author's public display name. The browser SHALL obtain it from a same-origin route scoped to the active share and comment. Each request SHALL require current group membership for both the viewer and the author. The route SHALL prevent shared caching. A missing avatar, a deleted account, loss of author membership or a failed image load SHALL display the default avatar.

#### Scenario: A member sees an updated avatar beside a comment

- **GIVEN** a current group member left a comment on an active share and replaces their avatar
- **WHEN** another current group member loads that comment
- **THEN** the board shows the updated avatar beside the author's public display name
- **AND** the board displays the default avatar if the current image is unavailable

#### Scenario: An old avatar link cannot outlive its share or access

- **WHEN** an outsider, a removed viewer, or a member using a withdrawn share requests a comment avatar
- **THEN** the request returns no image data
- **AND** a comment whose author has left the group displays the default avatar


<!-- @trace
source: group-conversations-and-invited-trials
updated: 2026-12-16
code:
  - apps/accounts/avatars.py
  - apps/accounts/email_backend.py
  - apps/accounts/views.py
  - apps/chess/apps.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/group_chat.py
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0029_group_chat_message.py
  - apps/chess/migrations/0030_group_chat_images.py
  - apps/chess/migrations/0031_group_game_comments.py
  - apps/chess/migrations/0032_oracle_twenty_point_scoring.py
  - apps/chess/migrations/0033_oracle_trial_invitations.py
  - apps/chess/migrations/0034_weekly_oracle_leaderboard.py
  - apps/chess/migrations/0035_oracle_trial_settled_at.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_comments.css
  - apps/chess/static/chess/js/group_chat.js
  - apps/chess/static/chess/js/group_comments.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/group_comments.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
  - apps/chess/templates/chess/weekly_oracle.html
  - apps/chess/trial_email.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/chess/weekly_oracle.py
  - apps/chess/weekly_oracle_views.py
  - apps/core/migrations/0002_group_chat_notifications.py
  - apps/core/migrations/0003_workspace_notification_retention.py
  - apps/core/models.py
  - apps/core/notifications.py
  - apps/core/static/core/css/workspace_notifications.css
  - apps/core/static/core/js/workspace_notifications.js
  - apps/core/tasks.py
  - apps/core/templates/core/workspace.html
  - apps/core/views.py
  - config/settings/base.py
tests:
  - apps/accounts/test_email_backend.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_result_display.py
  - apps/chess/test_group_chat.py
  - apps/chess/test_group_chat_client.cjs
  - apps/chess/test_group_comments.py
  - apps/chess/test_group_comments_client.cjs
  - apps/chess/test_oracle_scoring_v2.py
  - apps/chess/test_oracle_settlement.py
  - apps/chess/test_trial_email.py
  - apps/chess/test_weekly_oracle.py
  - apps/chess/test_weekly_oracle_publication.py
  - apps/core/test_workspace_notifications.cjs
  - apps/core/test_workspace_notifications.py
-->

---
### Requirement: Players can expand and restore the shared game comment board

The comment board SHALL offer an expand control that opens a larger view of the same discussion on desktop and mobile. Readers SHALL be able to close that view through a close control or the Escape key, after which focus SHALL return to the expand control. Expanding and closing SHALL preserve loaded comments, pagination state, the unsent draft and the selected replay move.

#### Scenario: A player expands the board while writing a comment

- **GIVEN** a player has loaded earlier comments, typed an unsent draft and selected a replay move
- **WHEN** the player expands the comment board and then closes the larger view
- **THEN** the loaded comments, draft and selected move are preserved
- **AND** pressing Escape to close returns focus to the expand control

<!-- @trace
source: group-conversations-and-invited-trials
updated: 2026-12-16
code:
  - apps/accounts/avatars.py
  - apps/accounts/email_backend.py
  - apps/accounts/views.py
  - apps/chess/apps.py
  - apps/chess/challenge_scoring.py
  - apps/chess/challenge_sessions.py
  - apps/chess/challenge_views.py
  - apps/chess/group_chat.py
  - apps/chess/group_membership.py
  - apps/chess/group_share_views.py
  - apps/chess/migrations/0029_group_chat_message.py
  - apps/chess/migrations/0030_group_chat_images.py
  - apps/chess/migrations/0031_group_game_comments.py
  - apps/chess/migrations/0032_oracle_twenty_point_scoring.py
  - apps/chess/migrations/0033_oracle_trial_invitations.py
  - apps/chess/migrations/0034_weekly_oracle_leaderboard.py
  - apps/chess/migrations/0035_oracle_trial_settled_at.py
  - apps/chess/models.py
  - apps/chess/static/chess/css/group_chat.css
  - apps/chess/static/chess/css/group_comments.css
  - apps/chess/static/chess/js/group_chat.js
  - apps/chess/static/chess/js/group_comments.js
  - apps/chess/tasks.py
  - apps/chess/templates/chess/challenge_group.html
  - apps/chess/templates/chess/challenge_play.html
  - apps/chess/templates/chess/challenge_result.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/group_chat.html
  - apps/chess/templates/chess/partials/group_comments.html
  - apps/chess/templates/chess/partials/weekly_oracle_board.html
  - apps/chess/templates/chess/weekly_oracle.html
  - apps/chess/trial_email.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/chess/weekly_oracle.py
  - apps/chess/weekly_oracle_views.py
  - apps/core/migrations/0002_group_chat_notifications.py
  - apps/core/migrations/0003_workspace_notification_retention.py
  - apps/core/models.py
  - apps/core/notifications.py
  - apps/core/static/core/css/workspace_notifications.css
  - apps/core/static/core/js/workspace_notifications.js
  - apps/core/tasks.py
  - apps/core/templates/core/workspace.html
  - apps/core/views.py
  - config/settings/base.py
tests:
  - apps/accounts/test_email_backend.py
  - apps/chess/test_challenge_groups.py
  - apps/chess/test_challenge_privacy.py
  - apps/chess/test_challenge_result_display.py
  - apps/chess/test_group_chat.py
  - apps/chess/test_group_chat_client.cjs
  - apps/chess/test_group_comments.py
  - apps/chess/test_group_comments_client.cjs
  - apps/chess/test_oracle_scoring_v2.py
  - apps/chess/test_oracle_settlement.py
  - apps/chess/test_trial_email.py
  - apps/chess/test_weekly_oracle.py
  - apps/chess/test_weekly_oracle_publication.py
  - apps/core/test_workspace_notifications.cjs
  - apps/core/test_workspace_notifications.py
-->

---
### Requirement: Shared review key moves navigate the replay board

An authorized viewer of an active share SHALL be able to select a key move in the post-game review and see the position after that move on the same shared replay board. The page SHALL close the review, expose the resulting board and current move to the viewer, and allow replay navigation from the selected position. The shared review SHALL use the existing read-only review and group authorization. A key move SHALL be actionable only if its index identifies a recorded position after a move.

#### Scenario: A group member jumps from analysis to a position

- **GIVEN** an approved group member who did not share the game opens an active share with a completed review
- **WHEN** the member activates a valid key move in the review
- **THEN** the review closes, the shared replay shows the position after that move, and the current position is reachable by keyboard focus
- **AND** the previous and next controls operate from that position without reloading the page

##### Example: Jump to White's second move

- **GIVEN** the recorded game begins 1. e4 e5 2. Nf3 and the review marks Nf3 with index 3
- **WHEN** the member selects Nf3
- **THEN** the shared board shows the knight on f3 after Nf3
- **AND** selecting the previous position shows the knight on g1 after Black's e5

#### Scenario: A review contains an unavailable position

- **WHEN** the replay cannot be reconstructed or a review item has an invalid or out-of-range move index
- **THEN** the item offers no jump and the board does not move to a different position

#### Scenario: Analysis is unavailable

- **WHEN** the share has a usable replay and its analysis is missing, pending, disabled, or failed
- **THEN** the review reports the applicable state and the member can still navigate the replay using its available controls
- **AND** reading the share does not schedule a review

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