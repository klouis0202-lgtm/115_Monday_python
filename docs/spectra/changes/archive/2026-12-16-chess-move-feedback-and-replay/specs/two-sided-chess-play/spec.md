## MODIFIED Requirements

### Requirement: Game mode selection

When creating a game, the system SHALL offer control of both sides with Stockfish analysis, play against the computer, and manual play without live Stockfish assistance. Each mode SHALL require a White or Black selection. In manual play, the selection SHALL determine the initial board orientation and the owner SHALL control both sides in turn. Existing control-both-sides and computer games SHALL retain their modes. The server SHALL reject unsupported mode values.

#### Scenario: Create a computer game

- **WHEN** the owner chooses play against the computer and selects Black
- **THEN** the system creates a computer game with Black as the player's side

#### Scenario: Unsupported mode submitted

- **WHEN** a user submits an unsupported mode value directly
- **THEN** the system rejects the request and creates no game

#### Scenario: Open an existing control-both-sides game

- **WHEN** the owner opens a saved control-both-sides game
- **THEN** the saved game still allows control of both sides

#### Scenario: Create a game for manual play

- **WHEN** the owner selects manual play without live Stockfish assistance and chooses Black
- **THEN** the game is saved in manual mode with Black initially at the bottom of the board
- **AND** the owner can make legal moves for White and Black in turn

### Requirement: Legal moves for both sides

In control-both-sides and manual games, the owner SHALL be able to move either side in turn according to standard chess rules, including castling, en passant and promotion. In all playable modes, the server SHALL validate player moves and persist the move history and current position after an accepted move. If the server rejects an illegal move, the page SHALL show a visible and accessible warning near the board and permit another attempt without altering the saved position or move history. An outdated position or a turn on which the player cannot move SHALL receive a distinct message.

#### Scenario: Both sides move

- **WHEN** the owner of a control-both-sides game moves e2 to e4 and then e7 to e5
- **THEN** both moves are saved and the restored board shows both moves

#### Scenario: Illegal or stale move

- **WHEN** a player attempts an illegal move or submits a move based on an outdated position in a supported mode
- **THEN** the system rejects it, reports the reason near the board, and preserves the saved position and move history
- **AND** a rejection for an illegal move permits another attempt

##### Example: An illegal opening move in each mode

| Mode | Attempt | Outcome |
| --- | --- | --- |
| Control both sides | White moves e2 to e5 from the starting position | Illegal move warning, unchanged position and history |
| Play against the computer as White | White moves e2 to e5 from the starting position | Illegal move warning, unchanged position and history |
| Manual play | White moves e2 to e5 from the starting position | Illegal move warning, unchanged position and history |

### Requirement: Engine startup and lifecycle

Opening an accessible ongoing game in a Stockfish-enabled mode SHALL start a Stockfish process and report its readiness. The system SHALL report startup failure and allow retry, without preventing manual moves. Engine resources SHALL be released on departure or expiration of the page lease. For a manual game, the game UI and server SHALL NOT start or manage a live engine lease, run live engine analysis, or request a computer move. Direct live engine requests for a manual game SHALL be rejected before calling Stockfish. Finished manual games SHALL use the post-game analysis workflow when enabled.

#### Scenario: Engine cannot start

- **WHEN** Stockfish is missing or fails to become ready
- **THEN** the page shows an error and retry option without claiming the engine is ready

#### Scenario: Page disappears

- **WHEN** an open page stops renewing its lease
- **THEN** its engine process is stopped after the lease expires

#### Scenario: Finish and review a game with Stockfish unavailable

- **WHEN** a player creates, plays, finishes, and reopens a manual game while Stockfish is unavailable
- **THEN** the game remains playable and the completed game can be replayed from its recorded moves even when Stockfish analysis is unavailable
- **AND** manual play does not make live engine requests
