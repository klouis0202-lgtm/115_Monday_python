## ADDED Requirements

### Requirement: Current members discuss each active shared game

The shared replay page SHALL provide a plain-text comment board with each comment's public author name and timestamp. Current members SHALL read and post only against an active share in their own group. Comment history SHALL belong to the individual share and SHALL be available independently of engine review. Revoking the source game or room, withdrawing the share or removing the member SHALL deny the applicable comment requests.

#### Scenario: One game is shared to two groups

- **WHEN** an approved member posts a comment on the share in group A
- **THEN** other current members of group A can read it on that share
- **AND** the separate share in group B does not display it

#### Scenario: An old share link loses access

- **WHEN** an otherwise authorized member tries to read or post comments after the share is withdrawn or the source becomes inaccessible
- **THEN** the request returns 404
- **AND** creating a new share starts a new conversation

### Requirement: Shared game comments show the author's avatar

The comment board SHALL display the current profile avatar beside an authorized comment author's public display name. The browser SHALL obtain it from a same-origin route scoped to the active share and comment. Each request SHALL require current group membership for both the viewer and the author. The route SHALL prevent shared caching. A missing avatar, a deleted account, loss of author membership or a failed image load SHALL display the default avatar.

#### Scenario: A member sees an updated avatar beside a comment

- **GIVEN** a current group member left a comment on an active share and replaces their avatar
- **WHEN** another current group member loads that comment
- **THEN** the board shows the updated avatar beside the author's public display name
- **AND** the board displays the default avatar if the current image is unavailable

#### Scenario: An old avatar link cannot outlive its share or access

- **WHEN** an outsider, a removed viewer, or a member using a withdrawn share requests a comment avatar
- **THEN** the request returns no image data
- **AND** a comment whose author has left the group displays the default avatar

### Requirement: Players can expand and restore the shared game comment board

The comment board SHALL offer an expand control that opens a larger view of the same discussion on desktop and mobile. Readers SHALL be able to close that view through a close control or the Escape key, after which focus SHALL return to the expand control. Expanding and closing SHALL preserve loaded comments, pagination state, the unsent draft and the selected replay move.

#### Scenario: A player expands the board while writing a comment

- **GIVEN** a player has loaded earlier comments, typed an unsent draft and selected a replay move
- **WHEN** the player expands the comment board and then closes the larger view
- **THEN** the loaded comments, draft and selected move are preserved
- **AND** pressing Escape to close returns focus to the expand control
