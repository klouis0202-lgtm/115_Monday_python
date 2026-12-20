# legal-move-targets Specification

## Purpose

Show the legal destinations of a selected piece during live chess play so players can choose a move before submitting it.

## Requirements

### Requirement: Select a piece to see its legal destinations

In an ongoing control-both-sides, play-against-computer, or manual game, the board SHALL show exactly the legal destination squares of the selected piece for the side to move. In a play-against-computer game, selection SHALL be available only during the player's turn. The board SHALL distinguish capture and non-capture destinations visually and expose the distinction to assistive technology. The destinations SHALL be determined by chess rules independently of engine suggestions.

#### Scenario: Select an opening pawn in each mode

- **WHEN** the player selects the white pawn on e2 in the starting position and is allowed to move White
- **THEN** the board marks only e3 and e4 as legal destinations

#### Scenario: Apply special moves and king safety

- **WHEN** a selected piece has a legal special move or a candidate move that leaves its own king in check
- **THEN** the board includes legal castling, en passant, and promotion destinations when available, excludes any move that leaves its own king in check, and marks en passant as a capture

#### Scenario: No piece can be selected

- **WHEN** the player tries to select a piece during the computer's turn or after the game has ended
- **THEN** the board shows no legal destinations
- **WHEN** the player begins selection on an empty square, an opposing piece, or a piece with no legal moves
- **THEN** the board shows no selection or legal destinations


<!-- @trace
source: show-legal-move-targets
updated: 2026-12-20
code:
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/game_replay.html
  - apps/chess/views.py
tests:
  - apps/chess/test_game_detail.cjs
  - apps/chess/test_legal_move_targets.py
-->

---
### Requirement: Keep destinations tied to the current selection and position

The board SHALL support legal destination selection with pointer and keyboard input. The board SHALL update marks when selection changes, and SHALL submit a move only for a legal destination of the selected piece. A promotion destination SHALL be marked once and a promotion piece SHALL be selected before submission. The server SHALL continue to validate submitted moves against the saved game position.

#### Scenario: Change, cancel, or preserve a selection

- **WHEN** the player selects another piece with legal moves
- **THEN** the board replaces the previous destinations with the newly selected piece's destinations
- **WHEN** the player selects the same square again
- **THEN** the board clears the selection and its destinations
- **WHEN** the player selects another square that is neither a legal destination nor an eligible starting square
- **THEN** the board keeps its current selection and submits no move

#### Scenario: Select a promotion destination

- **WHEN** the player selects a marked promotion square
- **THEN** the board requests a promotion choice before submitting the move
- **WHEN** the player cancels that choice
- **THEN** the board retains the selection and submits no move

#### Scenario: Flip or update the board

- **WHEN** the player flips the board with a selection active
- **THEN** the destinations remain attached to the same coordinates
- **WHEN** a move is submitted, succeeds, or is rejected because the position has changed
- **THEN** the previous destination marks are cleared, and the board SHALL NOT display destinations from an outdated position

<!-- @trace
source: show-legal-move-targets
updated: 2026-12-20
code:
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/templates/chess/challenge_base.html
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/game_replay.html
  - apps/chess/views.py
tests:
  - apps/chess/test_game_detail.cjs
  - apps/chess/test_legal_move_targets.py
-->