## ADDED Requirements

### Requirement: Local account owners can set a public display name

ChessOracle SHALL accept an optional public display name at local signup and SHALL let an authenticated local account owner update their own public display name. It SHALL trim surrounding whitespace, apply the profile field's length limit, and reject a nonblank name that contains a full email address or equals the private username without regard to case. If the public display name is blank, ChessOracle SHALL use the neutral player label. A successful public name update SHALL be reflected by subsequent room pages and room-list responses, including previously cached listings.

#### Scenario: A verified new account displays the submitted name

- **GIVEN** a player submits ` 小棋 ` as the public display name and completes email verification
- **WHEN** the player signs in and opens their room list and room
- **THEN** the greeting, room creator label, and room-list `owner_name` show `小棋`

#### Scenario: An existing account changes its neutral label

- **GIVEN** a signed-in owner has a generated display name and a cached room list
- **WHEN** the owner saves `小棋` using the room-list name settings
- **THEN** the owner sees `小棋` in the greeting, creator label, and next room-list response

#### Scenario: A submitted name would expose private data

- **WHEN** a local signup or authenticated name update submits a public name that contains a full email address or equals the private username without regard to case
- **THEN** the form identifies the public-name error and does not save it

##### Example: Private identifier checks

| Private username | Submitted public name | Expected result |
| --- | --- | --- |
| `quietrook` | `QuietRook` | Public-name error |
| `quietrook` | `Rook <rook@example.com>` | Public-name error |
| `quietrook` | `小棋` | Name accepted |

#### Scenario: An unauthenticated visitor attempts to change a name

- **WHEN** a visitor without a signed-in account submits a name update
- **THEN** ChessOracle requires authentication and no account name changes

## MODIFIED Requirements

### Requirement: Player name privacy

ChessOracle SHALL keep private signup usernames separate from player-facing display names. Room pages and room-list response data SHALL use a display name or a safe fallback and SHALL NOT expose a full email address or derive displayed names from a private signup username.

#### Scenario: Room owner did not supply a private username

- **WHEN** a new local account whose private username equals its full email creates a room without supplying a public name
- **THEN** the room's creator label and room-list owner name display a neutral player name without the email

##### Example: Room data uses the display name

- **GIVEN** a player's private username is `rook@example.com` and the player's generated display name is `Player 217`
- **WHEN** the player opens their room and loads their room list
- **THEN** the creator label and `owner_name` show `Player 217`

#### Scenario: Legacy display fallback resembles an email

- **WHEN** the existing fallback for a room owner would expose a full email address as the displayed name
- **THEN** ChessOracle supplies a neutral player name in the page and the room-list response
