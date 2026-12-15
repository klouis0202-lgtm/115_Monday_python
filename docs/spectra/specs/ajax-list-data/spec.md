# ajax-list-data Specification

## Purpose

Define asynchronous list data loading and responsive, paginated room lists.

## Requirements

### Requirement: Future list data is fetched asynchronously
The system SHALL fetch data for newly introduced or rewritten lists from the backend using AJAX. Existing lists outside this change are not required to be migrated by this change.

#### Scenario: A list is introduced or rewritten
- **WHEN** a developer introduces or rewrites a list
- **THEN** its list data is fetched asynchronously from the backend


<!-- @trace
source: ajax-room-lists-and-deletion
updated: 2026-11-23
code:
  - apps/chess/templates/chess/group_detail.html
  - staticfiles/chess/js/room_list.js
  - pyproject.toml
  - apps/chess/views.py
  - staticfiles/chess/js/room_delete.js
  - uv.lock
  - apps/chess/tests.py
  - staticfiles/chess/js/room_delete.9675b1326159.js.gz
  - apps/chess/static/chess/js/room_list.js
  - apps/chess/templates/chess/partials/room_list_content.html
  - staticfiles/chess/js/room_list.f6295a1674f9.js
  - apps/chess/templates/chess/partials/delete_controls.html
  - staticfiles/chess/js/room_delete.9675b1326159.js
  - staticfiles/chess/js/room_list.js.gz
  - apps/chess/static/chess/js/room_delete.js
  - apps/chess/urls.py
  - staticfiles/chess/js/room_delete.js.gz
  - apps/chess/templates/chess/room_list.html
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/room_list.f6295a1674f9.js.gz
  - test-api.py
-->

---
### Requirement: Room lists support server-side pagination

The system SHALL load the user's room list and their own rooms in an administered or joined group asynchronously in pages of 5, ordered by creation time and unique identifier descending. The backend SHALL filter data by room owner and, for group rooms, by the specified group after checking that the user administers it or is an approved member. The user's room list SHALL retain name search, display the filtered total, reset to page 1 on a new search, and preserve search and page in the URL. Group rooms SHALL preserve page in the URL. The backend SHALL return page metadata, reject malformed page numbers, and return the last available page for a requested page beyond the end; an empty result SHALL use page 1.

#### Scenario: Search and pagination

- **WHEN** an authenticated user searches for a room name and requests another page
- **THEN** the response contains only that user's matching rooms for the requested page and the filtered total

#### Scenario: Group access

- **WHEN** a user who neither administers the group nor is an approved member requests its rooms
- **THEN** the system returns 404 without revealing its rooms

#### Scenario: Approved member sees only owned group rooms

- **WHEN** an approved member requests a group containing rooms owned by multiple players
- **THEN** the response includes only rooms in that group owned by the requesting member

#### Scenario: List changes during navigation

- **WHEN** a request for an earlier search or page finishes after a newer request
- **THEN** the earlier response does not overwrite the newer state


<!-- @trace
source: player-group-rooms
updated: 2026-12-15
code:
  - apps/chess/forms.py
  - apps/chess/group_membership.py
  - apps/chess/migrations/0020_groupapplication_removed_status.py
  - apps/chess/models.py
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_member_detail.html
  - apps/chess/templates/chess/partials/delete_controls.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_form.html
  - apps/chess/templates/chess/room_list.html
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/core/static/core/css/navigation.css
  - apps/core/templates/core/home.html
  - apps/core/templates/core/partials/account_actions.html
  - apps/core/templates/core/partials/account_header.html
  - apps/core/templates/core/partials/workspace_header.html
  - apps/core/tests.py
  - templates/account/logout.html
tests:
  - apps/chess/test_group_membership.py
  - apps/chess/test_player_group_rooms.py
  - apps/chess/test_room_cache.py
  - apps/chess/test_room_list.cjs
  - apps/core/test_signed_in_navigation.py
-->

---
### Requirement: List loading states are understandable
The system SHALL expose accessible loading, empty, error and retry states, distinguish an empty list from no search matches, and guide users to sign in when their session expires.

#### Scenario: A request fails
- **WHEN** loading a room list fails
- **THEN** the interface displays an error and a retry action, without presenting the failure as an empty list

#### Scenario: Session expires
- **WHEN** a list request is unauthenticated
- **THEN** the endpoint returns 401 and the interface directs the user to sign in

<!-- @trace
source: ajax-room-lists-and-deletion
updated: 2026-11-23
code:
  - apps/chess/templates/chess/group_detail.html
  - staticfiles/chess/js/room_list.js
  - pyproject.toml
  - apps/chess/views.py
  - staticfiles/chess/js/room_delete.js
  - uv.lock
  - apps/chess/tests.py
  - staticfiles/chess/js/room_delete.9675b1326159.js.gz
  - apps/chess/static/chess/js/room_list.js
  - apps/chess/templates/chess/partials/room_list_content.html
  - staticfiles/chess/js/room_list.f6295a1674f9.js
  - apps/chess/templates/chess/partials/delete_controls.html
  - staticfiles/chess/js/room_delete.9675b1326159.js
  - staticfiles/chess/js/room_list.js.gz
  - apps/chess/static/chess/js/room_delete.js
  - apps/chess/urls.py
  - staticfiles/chess/js/room_delete.js.gz
  - apps/chess/templates/chess/room_list.html
  - staticfiles/staticfiles.json
  - staticfiles/chess/js/room_list.f6295a1674f9.js.gz
  - test-api.py
-->

---
### Requirement: Room list responses use isolated server-side caching

The system SHALL cache successful room list API results using the configured default cache and its expiration, separating entries by authenticated user, list scope, search term and requested page. It SHALL authenticate, validate the page and verify the user's group administration or approved membership before returning a cached group result. Cached responses SHALL preserve the response format and list behavior, and errors SHALL NOT be cached.

#### Scenario: Repeated query

- **WHEN** an authenticated user repeats the same room list request before expiration without an intervening invalidation
- **THEN** the system reuses the cached result and returns the same list and pagination metadata

#### Scenario: Separate users and queries

- **WHEN** users or search terms, pages or group scopes differ
- **THEN** a result cached for one request SHALL NOT be returned for another distinct request

#### Scenario: Unauthorized group

- **WHEN** a user who neither administers the group nor is an approved member requests its room list after any group list has been cached
- **THEN** the system returns 404 without revealing cached data


<!-- @trace
source: player-group-rooms
updated: 2026-12-15
code:
  - apps/chess/forms.py
  - apps/chess/group_membership.py
  - apps/chess/migrations/0020_groupapplication_removed_status.py
  - apps/chess/models.py
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_detail.html
  - apps/chess/templates/chess/group_member_detail.html
  - apps/chess/templates/chess/partials/delete_controls.html
  - apps/chess/templates/chess/room_detail.html
  - apps/chess/templates/chess/room_form.html
  - apps/chess/templates/chess/room_list.html
  - apps/chess/tests.py
  - apps/chess/urls.py
  - apps/chess/views.py
  - apps/core/static/core/css/navigation.css
  - apps/core/templates/core/home.html
  - apps/core/templates/core/partials/account_actions.html
  - apps/core/templates/core/partials/account_header.html
  - apps/core/templates/core/partials/workspace_header.html
  - apps/core/tests.py
  - templates/account/logout.html
tests:
  - apps/chess/test_group_membership.py
  - apps/chess/test_player_group_rooms.py
  - apps/chess/test_room_cache.py
  - apps/chess/test_room_list.cjs
  - apps/core/test_signed_in_navigation.py
-->

---
### Requirement: Room list caches are invalidated after changes
The system SHALL invalidate the affected owner's room list results after successful committed room creation, room deletion or group deletion, including all search, page and group variants. Rolled-back or failed changes SHALL NOT invalidate results. A concurrent request started before invalidation SHALL NOT make its old result available to later requests under the new version.

#### Scenario: Create a matching room
- **GIVEN** a user has cached search results for "chess"
- **WHEN** that user successfully creates a room named "chess study"
- **THEN** the next search returns the new room and updated total

#### Scenario: Delete a room
- **WHEN** an owner successfully deletes a room after caching its list
- **THEN** the next list request excludes the room and returns updated pagination metadata

#### Scenario: Delete a group
- **WHEN** an owner successfully deletes a group after caching a room list
- **THEN** the next personal list shows its surviving rooms without that group

#### Scenario: Rolled back change
- **WHEN** a room creation transaction rolls back
- **THEN** previously cached list results remain valid

<!-- @trace
source: room-list-api-cache
updated: 2026-11-23
code:
  - .env.example
  - config/settings/base.py
  - apps/chess/room_cache.py
  - apps/chess/views.py
  - test-redis.py
  - uv.lock
  - pyproject.toml
  - test-api.py
tests:
  - apps/chess/test_room_cache.py
-->