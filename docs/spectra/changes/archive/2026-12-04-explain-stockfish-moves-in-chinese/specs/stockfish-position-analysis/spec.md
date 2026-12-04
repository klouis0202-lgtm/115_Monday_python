## ADDED Requirements

### Requirement: Explain the best move in Traditional Chinese

For each displayed best move, the system SHALL retain standard chess notation and display a plain-language Traditional Chinese explanation directly below it in the game analysis panel. The explanation SHALL describe the side to move, the moving piece, and its origin and destination squares. It SHALL describe captures, en passant, promotion, and castling when applicable. It SHALL identify the captured piece, the promotion piece, or the castling side and both pieces' square pairs, as applicable. It SHALL identify a check or checkmate delivered by the recommended move. The explanation SHALL follow the same position validity and visibility rules as the best move. The evaluation SHALL continue to follow the White perspective requirement.

#### Scenario: Identify the recommended move for either side

- **WHEN** the current position has a valid analysis result
- **THEN** the panel displays the standard notation and a Traditional Chinese sentence identifying the recommended side, piece and coordinates beneath it, alongside the existing White-perspective evaluation

##### Example: Recommendations for White and Black

| Position and move | Expected explanation |
| --- | --- |
| White to move, g1f3 | White knight moves from g1 to f3 |
| Black to move after e2e4, e7e5 | Black pawn moves from e7 to e5 |

#### Scenario: Explain special actions and immediate consequences

- **WHEN** the recommended move captures, captures en passant, promotes, castles, gives check, gives checkmate, or combines applicable actions
- **THEN** the explanation includes each applicable detail, including the off-destination pawn for en passant and both the king and rook movements for either castling side

##### Example: White captures en passant

- **GIVEN** the game begins with e2e4, a7a6, e4e5, d7d5
- **WHEN** analysis recommends e5d6
- **THEN** the explanation identifies White's pawn moving from e5 to d6 and capturing the Black pawn on d5 en passant

#### Scenario: Clear an unavailable or outdated explanation

- **WHEN** a new analysis is pending, an earlier result becomes stale, the analysis fails, or the game finishes
- **THEN** the panel displays no explanation for an unavailable or outdated best move, and a later valid result displays the explanation for its own move

##### Example: White's recommendation clears after White moves

- **GIVEN** the panel displays White's recommendation g1f3
- **WHEN** White plays g1f3 and Black's analysis begins
- **THEN** the White recommendation's explanation is absent while Black's analysis is pending
