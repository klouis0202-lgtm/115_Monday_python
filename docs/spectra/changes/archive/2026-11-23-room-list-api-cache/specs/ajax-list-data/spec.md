## ADDED Requirements

### Requirement: Room list responses use isolated server-side caching
The system SHALL cache successful room list API results using the configured default cache and its expiration, separating entries by authenticated user, list scope, search term and requested page. It SHALL authenticate, validate the page and verify group ownership before returning a cached result. Cached responses SHALL preserve the existing response format and list behavior, and errors SHALL NOT be cached.

#### Scenario: Repeated query
- **WHEN** an authenticated user repeats the same room list request before expiration without an intervening invalidation
- **THEN** the system reuses the cached result and returns the same list and pagination metadata

#### Scenario: Separate users and queries
- **WHEN** users or search terms, pages or group scopes differ
- **THEN** a result cached for one request SHALL NOT be returned for another distinct request

#### Scenario: Unauthorized group
- **WHEN** a user requests a different user's group after any group list has been cached
- **THEN** the system returns 404 without revealing cached data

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
