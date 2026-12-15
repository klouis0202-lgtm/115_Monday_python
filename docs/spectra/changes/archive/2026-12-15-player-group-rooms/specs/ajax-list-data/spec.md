## MODIFIED Requirements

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
