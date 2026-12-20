## MODIFIED Requirements

### Requirement: Shared navigation preserves page destinations

The system SHALL render the same primary header navigation on every full player-facing ChessOracle page, including the public home, chess rules, account pages, workspace, rooms, groups, games, replays and trial pages. The navigation SHALL expose the following links in order for signed-in players and anonymous visitors: My Rooms (我的房間) to the personal room list, My Groups (我的群組) to the group list, Oracle Trials (神諭試煉) to the trial home, and Workspace (工作區) to the workspace home. Each destination SHALL appear once in the header. All four links SHALL be visible and keyboard accessible on desktop and narrow screens without opening a menu. The header and page SHALL retain their page-specific destinations.

#### Scenario: Player-facing pages expose the same primary destinations

- **WHEN** a player or visitor opens a full player-facing page on desktop or a narrow screen
- **THEN** the header exposes all four primary links in the same order without requiring a menu

#### Scenario: Workspace navigation identifies the current section

- **WHEN** a user opens a room, group, trial or workspace page
- **THEN** the primary navigation marks just the associated link as current

#### Scenario: Account navigation reflects authentication

- **WHEN** an account page renders for an authenticated or anonymous user
- **THEN** it retains the return-home link, uses the shared My Rooms destination and retains the login link for anonymous users

#### Scenario: Guest signs in to reach a primary destination

- **WHEN** an anonymous visitor follows a primary navigation link and signs in successfully
- **THEN** the existing sign-in flow takes the visitor to the originally selected destination

#### Scenario: Page-specific destinations remain available

- **WHEN** a user opens the home, login, game, replay or trial page
- **THEN** the page's existing contextual links remain available, including home section anchors, return-home actions and return links to the originating room or group where applicable

### Requirement: Signed-in players have persistent workspace and logout controls

The system SHALL keep the Workspace link in the shared header navigation and the Logout button in the header account actions. Both controls SHALL stay usable while signed-in players scroll on desktop and narrow screens. Workspace SHALL open the authenticated workspace home. Logout SHALL require a CSRF-protected POST. Anonymous visitors SHALL see the Workspace link and SHALL NOT see the Logout button.

#### Scenario: Signed-in player navigates or signs out from any shared page

- **WHEN** a signed-in player uses the Workspace link or Logout button in the header
- **THEN** the corresponding action opens the workspace or ends the current session

#### Scenario: Anonymous player visits the public home

- **WHEN** an anonymous visitor opens the public home
- **THEN** the site header includes the Workspace link and omits the Logout button
