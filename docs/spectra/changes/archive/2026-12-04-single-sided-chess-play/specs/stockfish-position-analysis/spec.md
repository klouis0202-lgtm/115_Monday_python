## MODIFIED Requirements

### Requirement: Analyze the current position

In control-both-sides games, the system SHALL automatically analyze the saved current position after an engine becomes ready and after each successful move. It SHALL display the best legal move for the side to move in standard chess notation and SHALL NOT make the move automatically. The best-move and evaluation display SHALL be unavailable in computer games.

#### Scenario: Analyze when opening an ongoing game

- **WHEN** the owner opens an ongoing control-both-sides game and the engine becomes ready
- **THEN** analysis starts for the currently saved position without requiring a move, and the page distinguishes analysis in progress from the engine's ready state

##### Example: Open an existing game after e4

- **GIVEN** the saved moves contain White's opening move e2e4 and Black is to move
- **WHEN** the owner opens the game and the engine becomes ready
- **THEN** the page requests analysis of the saved position for Black and displays a legal Black move when the analysis completes

#### Scenario: Analyze after a move

- **WHEN** a player makes a legal move in a control-both-sides game and the engine is ready
- **THEN** the page displays the best legal response for the new position

#### Scenario: Finished game

- **WHEN** the saved control-both-sides game is finished
- **THEN** the page displays that analysis is unavailable for the finished game and displays no best move

#### Scenario: Open a computer game

- **WHEN** the owner opens an ongoing computer game
- **THEN** the page displays neither a suggested move nor a position evaluation

### Requirement: Analysis availability and authorization

Only the game owner with an active engine lease SHALL request analysis of a control-both-sides game. The page SHALL show analysis progress and a retry control on failure or engine unavailability, and manual moves SHALL remain available in that mode.

#### Scenario: Engine fails

- **WHEN** analysis times out or the engine exits in a control-both-sides game
- **THEN** the page reports failure, offers retry, and does not present stale analysis

#### Scenario: Another user requests analysis

- **WHEN** a user who does not own the game requests analysis
- **THEN** the request is denied without exposing the position or launching a search

#### Scenario: Direct analysis request for a computer game

- **WHEN** the owner of a computer game requests analysis using an active lease
- **THEN** the request is denied without returning a suggested move or starting an analysis search

