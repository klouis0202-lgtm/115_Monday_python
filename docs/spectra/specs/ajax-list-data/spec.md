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
The system SHALL load the user's room list and the rooms in an owned group asynchronously in pages of 5, ordered by creation time and unique identifier descending. The backend SHALL filter data by owner and, for group rooms, by the owned group. The user's room list SHALL retain name search, display the filtered total, reset to page 1 on a new search, and preserve search and page in the URL. Group rooms SHALL preserve page in the URL. The backend SHALL return page metadata, reject malformed page numbers, and return the last available page for a requested page beyond the end; an empty result SHALL use page 1.

#### Scenario: Search and pagination
- **WHEN** an authenticated user searches for a room name and requests another page
- **THEN** the response contains only that user's matching rooms for the requested page and the filtered total

#### Scenario: Group access
- **WHEN** a user requests rooms of another user's group
- **THEN** the system returns 404 without revealing its rooms

#### Scenario: List changes during navigation
- **WHEN** a request for an earlier search or page finishes after a newer request
- **THEN** the earlier response does not overwrite the newer state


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