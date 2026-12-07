## MODIFIED Requirements

### Requirement: Only key moves receive markers and explanations

In computer mode, the system SHALL select the player's analysis-supported major blunders and other moves by either side with evidence of a material shift, an opportunity converted, a consequential defense, or a decisive recorded outcome. In control-both-sides mode, the system SHALL apply the same engine-backed decision criteria to White and Black from the moving side's perspective and include moves that directly finish the game by checkmate or a board-determined draw. The chart SHALL keep its White perspective in control-both-sides mode, and the list and engine explanations SHALL identify sides as White and Black in that mode. In both modes, the system SHALL use the same selected moves for chart markers and the list beneath the chart. A marker SHALL link to the corresponding entry. Each entry SHALL give the actual move number, side, SAN and an explanation of its impact, distinguishing recorded events from engine assessments. The system SHALL generate move explanations only for selected moves. When the analysis completes with no selected moves, the list area SHALL state that no moves qualified.

#### Scenario: Computer move creates an opportunity

- **WHEN** a material change first appears after a computer move and the player's following move has no independent evidence of a key decision
- **THEN** the review attributes the turn to the computer move and does not flag the player's reply for that same shift

##### Example: The evaluation rises before the player replies

- **GIVEN** the player is White and the position changes from even to a forced mate for White after Black's eighteenth move
- **WHEN** the following White move has no separate evidence supporting selection
- **THEN** the opportunity is attributed to `18...` in the chart and list

#### Scenario: Key defense preserves the evaluation

- **WHEN** the actual player move preserves the position and a matched search establishes it as the only defense among the plausible replies examined that avoids material deterioration
- **THEN** the review selects the actual defense despite little change on the timeline and identifies the worsening continuations as engine assessments

#### Scenario: Ordinary moves remain part of the curve

- **WHEN** the game contains selected and ordinary moves
- **THEN** the timeline includes both, while the chart markers and the list contain the same selected moves and ordinary moves have no generated explanations

#### Scenario: Opposite sides qualify under the same criteria

- **WHEN** a move by either side materially worsens that side's position and a matched search finds a materially better legal alternative
- **THEN** the review marks that side's move as a major blunder, links to its explanation, and continues plotting the chart from White's perspective

##### Example: Black blunders and the White score rises

- **GIVEN** the White-perspective evaluation rises from +20 to +240 centipawns after Black's move and the matched search confirms a materially better move for Black
- **WHEN** the control-both-sides review displays the decision
- **THEN** the chart rises and the linked list entry identifies Black's move and describes the alternative by chess color

#### Scenario: White and Black can each earn a positive classification

- **WHEN** a matched search establishes that a move in control-both-sides mode converts an opportunity or preserves the moving side's position against materially worse alternatives
- **THEN** the review credits the moving side with the corresponding classification whether that side is White or Black

#### Scenario: Recorded finishing moves are listed

- **WHEN** an actual move in control-both-sides mode delivers checkmate or causes a board-determined draw
- **THEN** the review lists and marks that move with the recorded outcome
- **AND** a draw claimed without a new move produces no extra key-move entry

#### Scenario: A completed game has no qualifying moves

- **WHEN** review finishes without qualifying moves
- **THEN** the chart remains visible, there are no key-move markers, and the list states that no moves qualified

## ADDED Requirements

### Requirement: Existing control-both-sides reviews gain key moves on demand

When the owner requests review for a finished control-both-sides game whose saved review has only timeline analysis, the system SHALL retain usable timeline evaluations for the same game history and engine settings and queue the missing key-move analysis through the normal review workflow. The system SHALL distinguish a completed empty key-move result from analysis that still needs to run.

#### Scenario: A prior timeline-only review is opened

- **WHEN** an owner opens review for a finished control-both-sides game with a completed timeline-only review
- **THEN** the existing timeline is visible while the missing work runs, and concurrent requests start at most one active attempt for that review
- **AND** the dialog shows the finished key-move result when it becomes available

#### Scenario: Key-move completion survives repeated visits

- **WHEN** the owner reopens a review whose key-move analysis already completed with an empty list
- **THEN** the review uses the completed result and starts no additional analysis

