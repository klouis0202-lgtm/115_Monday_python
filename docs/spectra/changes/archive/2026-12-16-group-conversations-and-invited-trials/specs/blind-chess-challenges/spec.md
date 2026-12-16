## MODIFIED Requirements

### Requirement: Stockfish evidence supports comparable scores and playable explanations

The system SHALL score each answered question from the side-to-move perspective using the engine settings and scoring version saved at opening. New solo and multiplayer trials SHALL use the strongest server-configured Stockfish analysis at full engine strength and preserve its first-ranked move for each question. A new question SHALL award 20 points when the submitted move matches the saved first-ranked move, and from 0 to 19 points for any other legal move. The system SHALL display the applicable maximum of 20 points per question and 100 points per trial for that version. Previously opened trials SHALL retain their original scoring rules and maxima. Results SHALL show the submitted and recommended moves, available engine continuations playable on the board, and a Traditional Chinese explanation supported by those moves. Background scoring SHALL reuse valid compatible position and move analyses and preserve submissions while pending work is retried.

For a nonmatching move in a new trial, when both evaluations are numerical, the system SHALL compute loss as the recommended evaluation minus the submitted evaluation in centipawns, floored at 0. Loss of at least 100 centipawns SHALL score 0. Otherwise the score SHALL be 19 minus the integer quotient of the loss divided by 5, floored at 0. A nonmatching move that achieves or preserves a forced win by mate SHALL score 19. If the recommended move forces mate and the submitted move does not, it SHALL score 10 for a numeric evaluation of at least 100 centipawns in favor of the player, and 0 otherwise. A nonmatching move allowing the opponent a forced mate SHALL score 0. Incomplete analysis SHALL leave grading pending.

#### Scenario: The first-ranked move earns full credit in both modes

- **WHEN** players submit the saved first-ranked Stockfish move in a new solo trial and in a new multiplayer trial
- **THEN** each receives 20 points for the question
- **AND** a player who matches the preferred move on all five questions receives 100 points once the result is revealed

#### Scenario: Alternative moves receive differentiated scores

- **WHEN** a nonmatching move is graded in a new trial
- **THEN** its score reflects the evaluation loss or the applicable forced mate case

##### Example: Alternatives to a saved top move

| Input | Expected score |
| --- | --- |
| Numerical loss of 0 centipawns | 19 |
| Numerical loss of 15 centipawns | 16 |
| Numerical loss of 100 centipawns | 0 |
| An alternative that preserves a forced win by mate | 19 |
| An alternative that misses a forced mate and retains a 120-centipawn advantage | 10 |
| An alternative that allows a forced mate against the player | 0 |

#### Scenario: Both players choose the same move for the same position

- **WHEN** two submissions use the same verified position, history, move, and analysis settings
- **THEN** one compatible result supplies both scores and the same engine evidence without duplicate engine searches for that result

#### Scenario: A previously opened trial retains its version

- **WHEN** a player resumes an earlier trial or reopens a revealed trial after a source game is deleted or the engine or scoring version changes
- **THEN** the saved positions, their recorded answers or unanswered markers, recommendations, explanations and available scores use the trial's own record and original scoring version

### Requirement: The server selects five positions from site-wide finished games

The server's candidate pool SHALL include every finished game stored by the backend, regardless of owner, privacy, group, share status, or the player's game history. The system SHALL select exactly five distinct nonterminal positions with at least two legal moves, verified game history, and sufficient Stockfish evidence. It SHALL reconstruct each position immediately before the move being tested, including the reply after a key opposing move when the reply is being tested. An authenticated player with no finished games SHALL be able to start a solo challenge. A current group member with no finished games SHALL be able to host an invitation-based group challenge in their group.

#### Scenario: A new player receives positions from private and group games

- **GIVEN** a player has no saved games and the server has sufficient eligible positions in finished games belonging to other users, including private and group games
- **WHEN** the player starts a solo challenge or, as a current group member, opens a challenge in their group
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

### Requirement: Multiplayer uses one fixed set and a scheduled reveal

A group challenge host SHALL set a future reveal date and time shown with its time zone. The system SHALL give authorized participants, including the host if participating, the same five questions in the same order and close submissions at the scheduled reveal instant using server time. It SHALL recheck current group eligibility for room and leaderboard access. At or after reveal, it SHALL expose the prepared solutions and the player's own results to eligible viewers. For invitation-based trials, scheduled background work SHALL persist and publish the leaderboard once scoring is complete for every submitted answer, even if nobody opens the result page. Every invited participant SHALL be ranked, with each unanswered question contributing zero. Equal totals SHALL share a rank, and subsequent ranks SHALL account for the number of higher-scoring participants. Older trials SHALL retain their existing access and results rules, including exclusion of incomplete attempts from ranking.

#### Scenario: A request arrives on the reveal boundary

- **WHEN** the server checks a new submission at or after the scheduled reveal instant
- **THEN** the new submission is refused and prepared solutions become available to eligible viewers

##### Example: A 19:00 cutoff in Taipei

- **GIVEN** the host schedules reveal at 19:00 in Taipei
- **WHEN** the server checks a legal first submission at 18:59:59 local time
- **THEN** the submission is accepted
- **AND** a new submission checked at 19:00:00 local time is refused

#### Scenario: Scoring is still running at the scheduled reveal

- **WHEN** an invited participant still has a submitted answer awaiting a score at the reveal instant
- **THEN** prepared solutions are visible and the leaderboard shows scoring in progress
- **AND** the background job publishes no provisional standings and persists the final standings once all submitted answers have scores

#### Scenario: Partial and empty attempts are ranked

- **GIVEN** invited players A and B each score 80, C scores 40 from two answers, and D submits no answers
- **WHEN** scheduled settlement completes
- **THEN** the persisted ranking assigns A and B rank 1, C rank 3 with 40 points, and D rank 4 with 0 points
- **AND** repeating settlement produces the same totals and ranks without duplicate entries

#### Scenario: Nobody opens the result page

- **WHEN** a trial with no submissions reaches its deadline and the scheduled job processes it
- **THEN** all invited participants are saved with 0 points and tied at rank 1 before any result page is visited

#### Scenario: A player without current group eligibility requests the room

- **WHEN** a nonmember or removed member requests the current challenge room or leaderboard
- **THEN** the request returns no room data or leaderboard
- **AND** a participant with saved answers can still view their retained personal results from private history after reveal without receiving the room or leaderboard

## ADDED Requirements

### Requirement: Group members choose the participants of a new multiplayer trial

The group administrator and every approved member SHALL be able to create new multiplayer trials in that group. Creation SHALL require a nonempty roster selected from current group members, including the administrator. The chosen roster SHALL be saved at opening. Only invited members who still have group access SHALL be able to submit moves. The group trial list, trial page and revealed standings SHALL be accessible to current group members who are either invited or the host. The host SHALL be able to manage their trial and SHALL need to select themselves to submit moves. Existing trials SHALL remain available under their original authorization rules.

#### Scenario: An approved member invites selected members

- **GIVEN** an approved member hosts a trial in a group with members A, B and C and selects only A and B
- **WHEN** the trial opens
- **THEN** A and B can enter and answer, and C cannot see or open the trial or submit an answer
- **AND** the host can manage their trial without being entered in the leaderboard

#### Scenario: A roster is invalid or the creator lacks authority

- **WHEN** an account without current membership attempts creation, or a host submits an empty roster or selects an account outside the group's current membership
- **THEN** no trial opens and no invitation email is queued

#### Scenario: An invited member is removed

- **WHEN** an invited member loses group access after opening
- **THEN** the member loses room, answer and leaderboard access
- **AND** the original roster and accepted answers remain available to settlement

### Requirement: Invited members receive trial email and an unanswered reminder

Successful opening SHALL schedule one invitation email to each invited member other than the host. The system SHALL schedule one reminder at 30 minutes before cutoff for invited current members with at least one unanswered question. A trial opened at or inside the reminder window SHALL send only opening invitations. Both messages SHALL identify the trial, show the cutoff in Taipei time, and link to the signed-in trial page. The system SHALL verify eligibility before each send and SHALL suppress mail after cutoff or deletion. Retrying creation or delivery SHALL NOT create duplicate emails for an already accepted delivery.

#### Scenario: Only eligible invitees receive mail

- **GIVEN** the host selects A, B and C and leaves D off the roster
- **WHEN** the trial opens at 17:00 for a 19:00 cutoff
- **THEN** A, B and C receive individual invitations, and D receives none
- **AND** at 18:30 A receives a reminder if still a member with unfinished answers, B receives none if finished, and C receives none if removed

#### Scenario: The trial opens within the reminder window

- **WHEN** the host opens the trial at 18:45 for a 19:00 cutoff
- **THEN** only opening invitations are scheduled

#### Scenario: A background worker repeats a delivery attempt

- **WHEN** a send job repeats after a delivery has been accepted or the trial reaches cutoff before an eligible retry
- **THEN** no additional email is delivered for that trial, recipient and email type

### Requirement: Groups publish a weekly Oracle Trial leaderboard

The group home page SHALL display the current week's leaderboard at the bottom under the heading “誰是最接近神的玩家”. Only current group members, including the administrator, SHALL have access to the weekly board. A week SHALL start on Sunday at 00:00 Asia/Taipei and end immediately before the next Sunday at 00:00. An invitation-based group trial with the new 100-point scoring version SHALL count toward the week of its scheduled cutoff. Solo trials, other groups' trials and trials with the earlier scoring version SHALL be excluded. The current-week board SHALL rank participants from group trials already settled in that week. Each player's weekly score SHALL be the arithmetic mean of all their eligible trial totals, including any zero-point attempts. Ranks SHALL use the exact mean before display rounding. Equal means SHALL share a rank and subsequent ranks SHALL account for the number of higher-scoring players. The board SHALL show public display names, ranks, scores and trial counts.

Background work SHALL finalize each group and week after its end without a page visit. A weekly board awaiting an eligible trial result SHALL show settlement in progress until all required results are ready. The finalized board SHALL be saved once with a group-authorized link. Deleted trials SHALL be excluded if deleted before weekly finalization. After finalization of a nonempty board, the system SHALL send one settlement email with the covered dates and finalized board link to each current group member, including the administrator. The system SHALL recheck eligibility before sending. A retry SHALL NOT duplicate a saved board or an already accepted settlement email. An empty week SHALL show an empty result and SHALL NOT send a settlement email.

#### Scenario: The scheduled cutoff determines the trial's week

- **GIVEN** group trials are scheduled to close on a Saturday at 23:59:59 and the following Sunday at 00:00:00 in Taipei
- **WHEN** the weekly board is calculated, including a Saturday trial whose scores finish on Sunday
- **THEN** the Saturday trial belongs to the earlier week and the Sunday trial belongs to the new week

#### Scenario: The weekly board averages eligible trials

- **GIVEN** A has totals of 80 and 0 in the same group week, B has a total of 60, and C has totals of 70 and 50
- **WHEN** all three players' eligible trial totals are available
- **THEN** B and C share rank 1 with a score of 60, and A ranks 3 with a score of 40
- **AND** the board shows two trials for A and C and one trial for B

##### Example: Four trials yield a weekly score of 90

- **GIVEN** A has four eligible totals of 80, 85, 95 and 100 in the same week, adding up to 360
- **WHEN** the weekly leaderboard is calculated
- **THEN** A has a weekly score of 90 over four trials

#### Scenario: Email follows final publication

- **GIVEN** a nonempty week ends and one eligible trial still has pending scores
- **WHEN** scheduled work processes the week, then retries after that trial settles
- **THEN** no final table or settlement email is published while scoring is pending
- **AND** current group members receive one settlement email after the final board is saved even if the group page stays unopened

#### Scenario: An empty week generates no mail

- **WHEN** the weekly boundary passes for a group with no eligible trial in the finished week
- **THEN** that group has an empty result and receives no settlement email
