## Purpose

Enable a player to control both sides of a standard chess game while Stockfish starts when the game is opened.

## ADDED Requirements

### Requirement: Game mode selection
The system SHALL present control-both-sides and computer-controls-black options when creating a game. Only control-both-sides SHALL be available; the computer option SHALL be identified as unavailable and rejected by the server. Existing games SHALL use control-both-sides.

#### Scenario: Unavailable mode submitted
- **WHEN** a user submits computer-controls-black directly
- **THEN** the system rejects the request and creates no game

### Requirement: Legal moves for both sides
The owner SHALL be able to move either side in turn according to standard chess rules, including castling, en passant and promotion. The server SHALL validate moves and persist the move history and current position.

#### Scenario: Both sides move
- **WHEN** the owner moves e2 to e4 and then e7 to e5
- **THEN** both moves are saved and the restored board shows both moves

#### Scenario: Illegal or stale move
- **WHEN** a move is illegal or based on an outdated position
- **THEN** the system rejects it, reports the error, and preserves the current position

### Requirement: Game completion
The system SHALL record the result and prevent further moves after checkmate or automatic draw. The player SHALL be able to claim an eligible draw based on available game history.

#### Scenario: Checkmate
- **WHEN** a legal move checkmates the opposing king
- **THEN** the game is marked finished with the winning side and further moves are rejected

### Requirement: Engine startup and lifecycle
Opening an accessible game SHALL start a Stockfish process and report its readiness. The system SHALL report startup failure and allow retry, without preventing manual moves. Engine resources SHALL be released on departure or expiration of the page lease.

#### Scenario: Engine cannot start
- **WHEN** Stockfish is missing or fails to become ready
- **THEN** the page shows an error and retry option without claiming the engine is ready

#### Scenario: Page disappears
- **WHEN** an open page stops renewing its lease
- **THEN** its engine process is stopped after the lease expires

### Requirement: Game ownership
Only the room owner SHALL read or modify the game and start or manage its engine.

#### Scenario: Another user submits a move
- **WHEN** a non-owner submits a move or engine request
- **THEN** the system denies the request without changing the game or starting an engine
