## ADDED Requirements

### Requirement: Check and checkmate notifications during computer play

After a saved move produces check or checkmate, the game page SHALL display one non-modal notification on the updated board page. The notification SHALL identify the checked side for check and the winning side for checkmate. While the page remains open, the notification SHALL close automatically after 2 seconds. The notification SHALL leave legal play available during check. The page SHALL display the notification once for the move that triggered it.

#### Scenario: A move gives check

- **WHEN** the player or Stockfish moves and the saved move puts the other side in check without ending the game
- **THEN** the updated board page displays a notification naming the checked side and closes it automatically after 2 seconds if the page remains open
- **AND** the notification allows legal replies during that time

#### Scenario: A move gives checkmate

- **WHEN** the player or Stockfish moves and the saved move ends the game by checkmate
- **THEN** the updated board page displays only a checkmate notification naming the winner and closes it automatically after 2 seconds if the page remains open

#### Scenario: An ordinary move or a draw

- **WHEN** a saved move gives neither check nor checkmate, or the game ends in a draw
- **THEN** the page displays no check or checkmate notification

#### Scenario: The player reloads the board

- **WHEN** the player reloads or reopens the game after its move notification has been shown
- **THEN** the page does not repeat that notification
