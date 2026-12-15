# workspace-home Specification

## Purpose

The workspace home gives signed-in players one place to open their profile settings, rooms, and groups.

## Requirements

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

<!-- @trace
source: profile-avatars-r2
updated: 2026-12-15
code:
  - apps/accounts/avatars.py
  - apps/accounts/forms.py
  - apps/accounts/migrations/0004_userprofile_avatar_key.py
  - apps/accounts/models.py
  - apps/accounts/urls.py
  - apps/accounts/views.py
  - apps/chess/templates/chess/room_list.html
  - apps/core/templates/core/workspace.html
  - apps/core/urls.py
  - apps/core/views.py
  - config/settings/base.py
  - pyproject.toml
  - templates/account/display_name.html
  - templates/account/partials/avatar.html
  - uv.lock
tests:
  - apps/accounts/test_account_migration.py
  - apps/accounts/test_avatar.py
  - apps/core/test_workspace.py
-->