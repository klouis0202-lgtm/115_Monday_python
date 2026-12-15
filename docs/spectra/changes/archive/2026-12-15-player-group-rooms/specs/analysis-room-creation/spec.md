## Purpose

Players can create personal analysis rooms or their own rooms within player groups.

## ADDED Requirements

### Requirement: Group members can create their own rooms

Signed-in players SHALL be able to create a room without a group. Group administrators and approved members SHALL be able to create their own rooms in a group directly from its detail page. The server SHALL recheck eligibility when the form is submitted, assign ownership to the signed-in creator, and use the group in the direct creation route as the room's group. My Groups SHALL provide the player-group creation link. My Rooms and room creation forms SHALL omit group creation links.

#### Scenario: Member creates from a group page

- **WHEN** an approved member opens a group and saves a valid room from its creation link
- **THEN** the room belongs to that group and is owned by the member

#### Scenario: Unauthorized or forged group selection

- **WHEN** a player without group eligibility opens its room creation URL or submits a forged group selection
- **THEN** the system denies the request and creates no room in that group

#### Scenario: Players find group creation in My Groups

- **WHEN** a signed-in player opens My Groups, My Rooms and a room creation form
- **THEN** the group creation link appears in My Groups only

### Requirement: Player room screens omit special rules

Player room creation and room detail screens SHALL exclude special rules. Room creation SHALL ignore any special-rule values supplied in a submission and SHALL keep access to previously created rooms.

#### Scenario: Legacy form submission includes special rules

- **WHEN** a player supplies special-rule values with an otherwise valid room creation submission
- **THEN** the room stores no selected special rules, and its room detail omits the special rules section
