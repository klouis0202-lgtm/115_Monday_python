## MODIFIED Requirements

### Requirement: Analyze the current position

In control-both-sides games, the system SHALL automatically analyze the saved current position once the engine is ready and after each successful move. In computer games, the system SHALL provide that same live analysis in the board sidebar during the player's turn, including after the computer's move. In either mode, the sidebar SHALL show the best legal move for the side to move in standard chess notation and its White-perspective position evaluation. Analysis SHALL NOT play the suggested move. During the computer's turn, the existing computer move flow SHALL play at the configured strength and the sidebar SHALL NOT show a recommendation for the computer's position.

#### Scenario: Analyze when opening an ongoing game

- **WHEN** the owner opens an ongoing control-both-sides game and the engine becomes ready
- **THEN** analysis starts for the currently saved position without requiring a move, and the page distinguishes analysis in progress from the engine's ready state

##### Example: Open an existing game after e4

- **GIVEN** the saved moves contain White's opening move e2e4 and Black is to move
- **WHEN** the owner opens the game and the engine becomes ready
- **THEN** the page requests analysis of the saved position for Black and displays a legal Black move when the analysis completes

#### Scenario: Analyze after a move

- **WHEN** a player makes a legal move in a control-both-sides game and the engine is ready
- **THEN** the sidebar displays the best legal response and a White-perspective evaluation for the new position after either side moves

#### Scenario: Finished game

- **WHEN** the saved game is finished
- **THEN** the page displays that live analysis is unavailable and displays no best move

#### Scenario: Open a computer game on the player's turn

- **WHEN** the owner opens an ongoing computer game on the player's turn and the engine becomes ready
- **THEN** the sidebar shows a suggested move and evaluation for the saved position

#### Scenario: A computer move returns the turn to the player

- **WHEN** the computer plays a move and the game remains ongoing
- **THEN** the sidebar shows a suggested move and evaluation for the resulting saved position during the player's turn

##### Example: The player chooses Black

- **GIVEN** the player chose Black and the computer is about to make White's opening move
- **WHEN** the computer's opening move is saved
- **THEN** the sidebar analyzes the resulting position and shows a legal Black move with a White-perspective evaluation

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
