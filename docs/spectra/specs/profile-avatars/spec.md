# profile-avatars Specification

## Purpose

ChessOracle players can manage their own profile picture and see it in their account workspace. Production stores processed pictures in private Cloudflare R2 object storage.

## Requirements

### Requirement: Players manage their own avatar

ChessOracle SHALL let authenticated players upload, replace, and remove their own avatar on the profile page opened from My Rooms. Avatar changes SHALL require a CSRF-protected POST and derive the target account from the authenticated session. The profile page and My Rooms SHALL display the account's current avatar or a default image when no avatar is set or the image cannot load.

#### Scenario: Existing account has no avatar

- **WHEN** an authenticated player without a saved avatar opens the profile page or My Rooms
- **THEN** the page displays the default avatar and the profile page offers an upload form

#### Scenario: First upload or replacement succeeds

- **WHEN** an authenticated player saves a valid image and storage succeeds
- **THEN** the profile page and My Rooms show the newly saved avatar on the next load

#### Scenario: Player removes their avatar

- **WHEN** an authenticated player submits the remove action for their current avatar
- **THEN** the profile page and My Rooms display the default avatar on the next load

#### Scenario: Unauthorized change

- **WHEN** an unauthenticated request or a request without valid CSRF protection attempts to change an avatar
- **THEN** no avatar changes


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

---
### Requirement: Avatar uploads are validated and normalized

The system SHALL decode static JPEG, PNG, or WebP images and enforce a 5 MiB (5,242,880 byte) encoded size limit and a 16,000,000 pixel decoded size limit. It SHALL orient and center-crop an accepted image to a square WebP with an edge of at most 256 pixels, without upscaling. It SHALL discard the original filename and embedded metadata.

#### Scenario: Valid upload is converted

- **WHEN** a player uploads a supported static image within both limits
- **THEN** storage receives a square WebP within the output size limit and without the original filename or embedded metadata

#### Scenario: Invalid image is rejected

- **WHEN** a player uploads an empty file, corrupted image, unsupported format, animated image, or image exceeding either limit
- **THEN** the player sees a validation error and the previously displayed avatar is preserved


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

---
### Requirement: Avatar storage is private and updates preserve the current image

Production SHALL store avatar objects in private Cloudflare R2 using the configured user upload storage. Local development SHALL use the configured filesystem storage. The system SHALL store the current object key in the account profile and serve the image through a same-origin endpoint scoped to the logged-in account. Avatar responses SHALL prevent shared caching. Replacement and removal SHALL only attempt to delete the previous object after the new profile state commits. The system SHALL log object cleanup failures.

#### Scenario: Avatar read is scoped to the current account

- **WHEN** a browser requests an avatar through the account endpoint
- **THEN** an authenticated request can read only its own account's current avatar, and an unauthenticated request receives no avatar data

#### Scenario: Avatar storage fails during replacement

- **WHEN** storage cannot persist a validated replacement image
- **THEN** the player sees a retryable error and the previous image remains available

#### Scenario: Profile update fails after storage succeeds

- **WHEN** the system writes a new avatar object and the profile update rolls back
- **THEN** the previous avatar remains available and the system attempts to delete the unused new object after confirming that it has no profile reference

#### Scenario: Previous image cannot be deleted

- **WHEN** an avatar replacement or removal commits and deletion of the previous object fails
- **THEN** the committed profile state remains visible and the system logs the failed deletion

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