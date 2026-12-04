## Purpose

Provide Stockfish analysis of the current position while the player controls both sides of a chess game.

## ADDED Requirements

### Requirement: Analyze the current position
The system SHALL automatically analyze the saved current position after an engine becomes ready and after each successful move. It SHALL display the best legal move for the side to move in standard chess notation and SHALL NOT make the move automatically.

#### Scenario: Analyze when opening an ongoing game
- **WHEN** the owner opens an ongoing game and the engine becomes ready
- **THEN** analysis starts for the currently saved position without requiring a move, and the page distinguishes analysis in progress from the engine's ready state

##### Example: Open an existing game after e4
- **GIVEN** the saved moves contain White's opening move `e2e4` and Black is to move
- **WHEN** the owner opens the game and the engine becomes ready
- **THEN** the page requests analysis of the saved position for Black and displays a legal Black move when the analysis completes

#### Scenario: Analyze after a move
- **WHEN** a player makes a legal move and the engine is ready
- **THEN** the page displays the best legal response for the new position

#### Scenario: Finished game
- **WHEN** the saved game is finished
- **THEN** the page displays that analysis is unavailable for the finished game and displays no best move

### Requirement: Show white perspective evaluation
The system SHALL display the engine evaluation from White's perspective in pawns with two decimal places, with positive values favoring White and negative values favoring Black. A forced mate SHALL display the winning side and the reported mate distance instead of a pawn value.

#### Scenario: Centipawn conversion
- **WHEN** the engine reports an evaluation of 75 centipawns from White's perspective
- **THEN** the page displays +0.75 and indicates that the score is from White's perspective

#### Scenario: Mate evaluation
- **WHEN** the engine reports mate in three moves for Black from White's perspective
- **THEN** the page identifies Black as the winning side and shows mate in three moves

### Requirement: Reject stale analysis
The system SHALL associate results with the saved position and SHALL NOT display a result for an earlier position after the game changes.

#### Scenario: Position changes during analysis
- **WHEN** a move changes the saved position before an earlier analysis completes
- **THEN** the old result is discarded and the new position can be analyzed

### Requirement: Analysis availability and authorization
Only the game owner with an active engine lease SHALL request analysis. The page SHALL show analysis progress and a retry control on failure or engine unavailability, and manual moves SHALL remain available.

#### Scenario: Engine fails
- **WHEN** analysis times out or the engine exits
- **THEN** the page reports failure, offers retry, and does not present stale analysis

#### Scenario: Another user requests analysis
- **WHEN** a user who does not own the game requests analysis
- **THEN** the request is denied without exposing the position or launching a search
