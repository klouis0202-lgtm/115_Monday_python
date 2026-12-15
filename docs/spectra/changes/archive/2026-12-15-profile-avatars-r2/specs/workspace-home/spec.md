## Purpose

The workspace home gives signed-in players one place to open their profile settings, rooms, and groups.

## ADDED Requirements

### Requirement: Signed-in workspace home

The application SHALL use an authenticated workspace home as the default sign-in destination. A safe requested destination SHALL take precedence. The workspace home SHALL use the existing workspace palette and link to the profile editor, My Rooms, and My Groups.

#### Scenario: Sign-in opens the workspace

- **WHEN** a player signs in without a requested destination
- **THEN** the player lands on the workspace home with links to the profile editor, My Rooms, and My Groups

#### Scenario: Sign-in retains the requested destination

- **WHEN** a player signs in with a safe requested destination
- **THEN** the player is taken to that destination

#### Scenario: Guest requests the workspace

- **WHEN** an unauthenticated visitor requests the workspace home
- **THEN** the application redirects to sign-in
