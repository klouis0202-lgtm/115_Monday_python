## MODIFIED Requirements

### Requirement: Game mode selection

When creating a game, the system SHALL offer control of both sides and play against the computer. Both modes SHALL require the player to choose White or Black. Existing control-both-sides games SHALL retain their mode. The server SHALL reject unsupported mode values.

#### Scenario: Create a computer game

- **WHEN** the owner chooses play against the computer and selects Black
- **THEN** the system creates a computer game with Black as the player's side

#### Scenario: Unsupported mode submitted

- **WHEN** a user submits an unsupported mode value directly
- **THEN** the system rejects the request and creates no game

#### Scenario: Open an existing control-both-sides game

- **WHEN** the owner opens a saved control-both-sides game
- **THEN** the saved game still allows control of both sides

### Requirement: Legal moves for both sides

In control-both-sides games, the owner SHALL be able to move either side in turn according to standard chess rules, including castling, en passant and promotion. The server SHALL validate moves and persist the move history and current position.

#### Scenario: Both sides move

- **WHEN** the owner of a control-both-sides game moves e2 to e4 and then e7 to e5
- **THEN** both moves are saved and the restored board shows both moves

#### Scenario: Illegal or stale move

- **WHEN** a move in a control-both-sides game is illegal or based on an outdated position
- **THEN** the system rejects it, reports the error, and preserves the current position

