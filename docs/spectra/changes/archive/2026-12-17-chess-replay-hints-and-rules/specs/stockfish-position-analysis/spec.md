## MODIFIED Requirements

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
