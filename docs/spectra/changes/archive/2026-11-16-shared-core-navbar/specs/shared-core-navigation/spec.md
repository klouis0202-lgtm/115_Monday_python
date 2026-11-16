## Purpose

Shared core navigation gives pages reusable branding and navigation structure while retaining page-specific destinations and presentation.

## ADDED Requirements

### Requirement: Shared navigation preserves page destinations

The system SHALL render shared core navigation or branding for workspace, account layout, home, login and game pages while retaining each page's existing destinations and labels.

#### Scenario: Workspace navigation identifies the current section

- **WHEN** a user opens a room or group page
- **THEN** the navigation links to rooms and groups and marks the relevant section as current

#### Scenario: Account navigation reflects authentication

- **WHEN** the account layout renders for an authenticated or anonymous user
- **THEN** it retains the home link and displays the existing rooms or login link for that state

#### Scenario: Page-specific destinations remain available

- **WHEN** a user opens the home, login, or game page
- **THEN** its existing home section links, return-home link, or return-to-room link respectively remain available

### Requirement: Shared page layouts preserve content and extensions

The system SHALL provide a core-owned reusable layout for related workspace pages and retain page-specific title, content, styles, scripts and existing account layout extension blocks.

#### Scenario: A workspace page renders through the shared layout

- **WHEN** a room or group page renders
- **THEN** its title, content, theme and footer are present alongside the shared navigation

#### Scenario: Account layout extensions render

- **WHEN** an account template supplies head, body or extra content through its existing blocks
- **THEN** that content remains present in the rendered account page
