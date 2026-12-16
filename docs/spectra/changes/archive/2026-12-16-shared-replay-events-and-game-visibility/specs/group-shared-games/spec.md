## ADDED Requirements

### Requirement: Shared replay supports navigation by recorded move event

An authorized viewer of a shared game with valid recorded history SHALL be able to select recorded move events for captures, checks, checkmates, castling, and promotions using the same event labels and move notation as the owner replay. Selecting an event SHALL update the board and current move to the position immediately after the recorded move and mark the selected event as current. Event navigation SHALL work independently of engine review availability.

#### Scenario: Jump to a recorded capture while analysis is unavailable

- **GIVEN** a valid shared game includes a capture and no saved engine analysis is available
- **WHEN** an authorized viewer selects the capture event
- **THEN** the same page displays the board and notation immediately after the capture and indicates the current event
- **AND** the viewer can continue from that position using the normal replay controls

#### Scenario: Display a valid record without events

- **WHEN** an authorized viewer opens a shared game with valid history and no recorded move events
- **THEN** the page reports that no events were recorded and the normal replay controls remain available

#### Scenario: An invalid record has no event navigation

- **WHEN** an authorized viewer opens a shared game whose history cannot be reconstructed
- **THEN** the page reports that replay is unavailable and exposes no move-event controls

### Requirement: Game deletion revokes access through all group shares

Deleting the original game or its room from player access SHALL remove it from every group shared-game list and deny access to its group replay and review endpoints, including access via existing share identifiers.

#### Scenario: Source-game deletion invalidates multiple shares

- **GIVEN** a finished game is shared with groups A and B and an approved member has a direct replay and review link
- **WHEN** the game owner deletes the game from player access
- **THEN** both groups omit the game from their shared-game lists
- **AND** the existing replay and review links for both shares return 404 to otherwise authorized members
- **AND** other accessible shares in both groups remain listed


### Requirement: Shared game lists filter by game date

Group shared-game lists SHALL support an optional recorded game date filter before pagination and show both the game's recorded date and its local creation date and time before opening a share.

#### Scenario: Find shared games by game date

- **WHEN** a group member selects a date
- **THEN** only accessible games with that recorded date appear, with their local creation timestamps
