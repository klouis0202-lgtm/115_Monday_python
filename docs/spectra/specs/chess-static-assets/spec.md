# chess-static-assets Specification

## Purpose

Chess pages use app-scoped static assets to keep presentation and board interaction maintainable while preserving existing behavior.

## Requirements

### Requirement: Chess pages load their static assets

The system SHALL serve the extracted chess styles and board script through Django static assets while preserving the existing style cascade and page content.

#### Scenario: Workspace and game pages render

- **WHEN** a user opens a chess workspace or game page
- **THEN** its applicable extracted styles load and the page retains its existing appearance and content


<!-- @trace
source: split-chess-static
updated: 2026-11-16
code:
  - apps/chess/templates/chess/partials/dark_theme.html
  - apps/chess/tests.py
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/css/dark_theme.css
-->

---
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

<!-- @trace
source: split-chess-static
updated: 2026-11-16
code:
  - apps/chess/templates/chess/partials/dark_theme.html
  - apps/chess/tests.py
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/static/chess/css/game_detail.css
  - apps/chess/static/chess/css/dark_theme.css
-->