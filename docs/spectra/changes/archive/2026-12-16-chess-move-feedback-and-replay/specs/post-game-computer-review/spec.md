## MODIFIED Requirements

### Requirement: Review is available after computer play

When game review is enabled, the system SHALL offer a post-game review dialog to the owner of a finished control-both-sides, computer, or manual game. The dialog SHALL open automatically when a successful player move, computer move, or draw claim just ended the game. If that move shows a checkmate notification, the dialog SHALL open automatically after the notification closes. The first visit to that finished game in the current tab SHALL open the dialog even when the page did not receive the terminal action response. The system SHALL provide a way to dismiss and reopen the dialog. Reloading an already viewed finished game SHALL leave the dialog closed. The recorded board and result SHALL remain available while review is pending or unavailable. Finished manual games SHALL use the existing asynchronous Stockfish workflow with White-perspective scores and key-move criteria applied to both sides. Finishing by a move or a valid draw claim SHALL enqueue analysis once when enabled, and an owner opening an older finished manual game SHALL be able to start missing analysis. Only the owner of an eligible game SHALL be able to access the private review endpoint or request analysis generation. An administrator or approved member of a group SHALL be able to read existing matching review data for a game through an active share to that group. The shared review endpoint SHALL be read-only and SHALL NOT generate or retry analysis. When matching review data is unavailable, the shared page SHALL report its status and preserve access to valid recorded positions.

#### Scenario: Finished game opens while evaluation is pending

- **WHEN** the owner opens a finished computer game before its review is ready
- **THEN** the page shows the saved board and result and indicates that review is pending

#### Scenario: A completed game opens its review automatically

- **WHEN** a successful player move, computer move, or draw claim changes an active game in any supported mode to finished
- **THEN** the game page automatically opens the review dialog and shows the review's current status or the available trend chart
- **AND** when a checkmate notification is shown, it closes before the review dialog opens

##### Example: Endings that open the dialog

| Successful final action | Official result | Dialog |
| --- | --- | --- |
| Owner delivers White checkmate in control-both-sides mode | `1-0` | Opens once after the checkmate notification closes |
| Black computer delivers checkmate in computer mode | `0-1` | Opens once after the checkmate notification closes |
| Owner claims a valid threefold repetition in either mode | `1/2-1/2` | Opens once with no extra recorded move |

#### Scenario: First visit to a finished game recovers a missed transition

- **WHEN** the owner first opens a finished game in the current tab without having received its terminal action response
- **THEN** the review dialog opens with the current review status or trend chart, and reloading the page after dismissing the dialog leaves it closed

#### Scenario: Review finishes while the dialog is open

- **GIVEN** the dialog is open while the review is still processing
- **WHEN** the review becomes available
- **THEN** the dialog shows the trend chart from the starting position through both sides' recorded moves without requiring another click

#### Scenario: Review dialog can be dismissed and reopened

- **WHEN** the owner dismisses the review dialog or returns to a previously finished computer game
- **THEN** the saved board and official result are accessible and the owner can open the review dialog again from the game page

#### Scenario: Review requested outside its scope

- **WHEN** a non-owner requests the private review endpoint, or the owner requests one for an ongoing or legacy game
- **THEN** the system exposes no review and starts no review work

#### Scenario: Read existing analysis through a valid share

- **GIVEN** an eligible finished game has saved analysis and an active share in the viewer's group
- **WHEN** an approved member requests analysis through the shared page
- **THEN** the member sees the matching saved trend and key moves when present
- **AND** the request does not create, change, or queue analysis

#### Scenario: Shared analysis is not ready

- **WHEN** a member opens a valid share whose matching analysis is missing, pending, disabled, or failed
- **THEN** the group share shows the analysis status and permits replay of the valid recorded moves
- **AND** the member cannot start or retry analysis


#### Scenario: A finished manual game receives Stockfish analysis

- **WHEN** an owner finishes a manual game or opens one with missing analysis while review is enabled
- **THEN** the existing background workflow produces and reuses saved White-perspective scores and key moves
- **AND** pending or failed analysis does not block replay

#### Scenario: All modes link key moves to replay positions

- **WHEN** the owner selects a key move from the Stockfish analysis list in any supported mode
- **THEN** the link opens the owner's replay at the position immediately after the selected move
