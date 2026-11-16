## Purpose

Chess pages use app-scoped static assets to keep presentation and board interaction maintainable while preserving existing behavior.

## ADDED Requirements

### Requirement: Chess pages load their static assets

The system SHALL serve the extracted chess styles and board script through Django static assets while preserving the existing style cascade and page content.

#### Scenario: Workspace and game pages render

- **WHEN** a user opens a chess workspace or game page
- **THEN** its applicable extracted styles load and the page retains its existing appearance and content

### Requirement: Board interaction remains available

The game page SHALL preserve board selection, keyboard navigation, and orientation switching using the rendered board data.

#### Scenario: Select and flip a valid board

- **WHEN** a user selects a square and flips the board
- **THEN** selection information is shown and the board and player labels reflect the new orientation

#### Scenario: Board cannot be rendered

- **WHEN** the game page displays a board error without a board element
- **THEN** the error remains visible and the board script exits without attempting board interaction

#### Scenario: JavaScript is disabled

- **WHEN** a valid game page is opened without JavaScript
- **THEN** the rendered board and the existing explanatory message remain visible
