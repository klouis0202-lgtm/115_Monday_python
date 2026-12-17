## ADDED Requirements

### Requirement: Shared review key moves navigate the replay board

An authorized viewer of an active share SHALL be able to select a key move in the post-game review and see the position after that move on the same shared replay board. The page SHALL close the review, expose the resulting board and current move to the viewer, and allow replay navigation from the selected position. The shared review SHALL use the existing read-only review and group authorization. A key move SHALL be actionable only if its index identifies a recorded position after a move.

#### Scenario: A group member jumps from analysis to a position

- **GIVEN** an approved group member who did not share the game opens an active share with a completed review
- **WHEN** the member activates a valid key move in the review
- **THEN** the review closes, the shared replay shows the position after that move, and the current position is reachable by keyboard focus
- **AND** the previous and next controls operate from that position without reloading the page

##### Example: Jump to White's second move

- **GIVEN** the recorded game begins 1. e4 e5 2. Nf3 and the review marks Nf3 with index 3
- **WHEN** the member selects Nf3
- **THEN** the shared board shows the knight on f3 after Nf3
- **AND** selecting the previous position shows the knight on g1 after Black's e5

#### Scenario: A review contains an unavailable position

- **WHEN** the replay cannot be reconstructed or a review item has an invalid or out-of-range move index
- **THEN** the item offers no jump and the board does not move to a different position

#### Scenario: Analysis is unavailable

- **WHEN** the share has a usable replay and its analysis is missing, pending, disabled, or failed
- **THEN** the review reports the applicable state and the member can still navigate the replay using its available controls
- **AND** reading the share does not schedule a review
