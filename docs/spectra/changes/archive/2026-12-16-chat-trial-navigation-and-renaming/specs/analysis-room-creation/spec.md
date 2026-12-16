## ADDED Requirements

### Requirement: Room owners can rename their available rooms

An available room's detail SHALL offer a rename form to its owner, including for rooms assigned to a group. The server SHALL check room ownership and availability on submission. A valid submission SHALL update only the name, preserve the original room link, code, games, trials and group association, and refresh relevant room lists and name search on the next fetch.

#### Scenario: A player renames a room in a group

- **WHEN** a room owner submits a valid new name from the room detail after loading their room lists
- **THEN** the existing detail link SHALL show the new name, the personal and accessible group room lists SHALL show the new name, and personal room search SHALL match the new name

#### Scenario: A room rename fails validation or authorization

- **WHEN** the owner submits a blank name or a name beyond the supported length
- **THEN** the form SHALL display a validation error and preserve the stored name
- **WHEN** another user attempts to rename the room, including its group's administrator, or the target room has been revoked
- **THEN** the server SHALL reject the request and preserve the stored name
