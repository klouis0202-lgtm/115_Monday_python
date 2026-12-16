## MODIFIED Requirements

### Requirement: Analyze the current position

In control-both-sides games, the system SHALL automatically analyze the saved current position once the engine is ready and after each successful move. The board sidebar SHALL show up to three distinct legal candidate moves for the side to move, in Stockfish rank order, using standard chess notation and showing each candidate's projected White-perspective evaluation. The first row SHALL be identified as the Stockfish best move and SHALL retain its Traditional Chinese move explanation. When only one or two legal moves exist, successful analysis SHALL display that number of candidates. In computer games, the system SHALL provide live analysis in the board sidebar during the player's turn, including after the computer's move, and SHALL display a single best legal move in standard chess notation with its White-perspective evaluation. Live analysis SHALL NOT play any suggested move. During the computer's turn, the existing computer move flow SHALL play at the configured strength and the sidebar SHALL NOT show a recommendation for the computer's position. Manual games SHALL have no live analysis.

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

#### Scenario: Open a computer game on the player's turn

- **WHEN** the owner opens an ongoing computer game on the player's turn and the engine becomes ready
- **THEN** the sidebar shows one suggested move and its evaluation for the saved position

#### Scenario: A computer move returns the turn to the player

- **WHEN** the computer plays a move and the game remains ongoing
- **THEN** the sidebar shows one suggested move and its evaluation for the resulting saved position during the player's turn

##### Example: The player chooses Black

- **GIVEN** the player chose Black and the computer is about to make White's opening move
- **WHEN** the computer's opening move is saved
- **THEN** the sidebar analyzes the resulting position and shows a legal Black move with a White-perspective evaluation

#### Scenario: Open an ongoing manual game

- **WHEN** the owner opens an ongoing manual game or saves a move in that game
- **THEN** the game page does not start live Stockfish analysis or display candidate moves
