## ADDED Requirements

### Requirement: Group administrators can rename their groups

The group detail SHALL offer a rename form to the group administrator. A successful submission SHALL update only the group's name, preserve its join code and existing links, and show the new name in the group detail, group list, and relevant room lists on the next fetch. The server SHALL check administrator ownership on submission.

#### Scenario: An administrator renames a group with member-owned rooms

- **WHEN** the administrator submits a valid new name after another room owner has loaded a room list containing the group
- **THEN** the original group link and join code SHALL remain usable, and the next room list response SHALL show the new group name
- **AND** this SHALL include a former member's personal room list if it still contains a room assigned to the group

#### Scenario: A group rename fails validation or authorization

- **WHEN** the administrator submits a blank name, a name beyond the supported length, or a name already used by another group they administer
- **THEN** the form SHALL display the relevant validation error and preserve the stored name
- **WHEN** someone other than the administrator attempts the rename
- **THEN** the server SHALL reject the request and preserve the stored name
