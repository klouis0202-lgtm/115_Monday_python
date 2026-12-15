## ADDED Requirements

### Requirement: Signed-in players have persistent workspace and logout controls

Signed-in players SHALL have access to Workspace and Logout controls in the upper-right shared site header on the home, workspace, account and game pages. The controls SHALL stay usable while scrolling on desktop and narrow screens. Workspace SHALL open the authenticated workspace home. Logout SHALL require a CSRF-protected POST. Anonymous visitors SHALL NOT see these signed-in controls.

#### Scenario: Signed-in player navigates or signs out from any shared page

- **WHEN** a signed-in player uses the Workspace link or Logout button in the header
- **THEN** the corresponding action opens the workspace or ends the current session

#### Scenario: Anonymous player visits the public home

- **WHEN** an anonymous visitor opens the public home
- **THEN** the site header omits the signed-in controls
