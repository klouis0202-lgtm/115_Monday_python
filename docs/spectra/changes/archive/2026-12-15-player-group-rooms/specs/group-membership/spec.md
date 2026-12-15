## MODIFIED Requirements

### Requirement: Approved members can see basic group information

My Groups SHALL display groups the signed-in player administers or belongs to, with name search. Administrators and approved members SHALL be able to view the group's name and a roster showing the public display names and roles of the administrator and approved members. Pending or rejected applicants SHALL NOT appear on the roster. Approved members SHALL be able to create and view their own group rooms. Membership SHALL NOT confer group administration or access to another player's rooms or games.

#### Scenario: Approval changes group visibility

- **WHEN** a pending applicant checks My Groups before and after approval
- **THEN** the group appears only after approval and its link opens the group information and roster

#### Scenario: Membership does not grant room or management access

- **WHEN** an approved member attempts to open an administrator's room or delete the group
- **THEN** the system denies those operations

#### Scenario: Group roster shows public names and roles

- **WHEN** a group administrator or approved member opens a group with approved, pending, and rejected applications
- **THEN** the roster shows the administrator and approved members with their public display names and roles

## ADDED Requirements

### Requirement: Administrators can remove approved members

The group administrator SHALL be able to remove an approved member from the roster through a confirmed, CSRF-protected POST. The server SHALL require the requesting account to administer the group and SHALL target the specific approved membership. Removing a membership SHALL revoke access to the group and its room creation while preserving the player's own rooms and games. A removed player SHALL be able to apply again and SHALL need fresh approval.

#### Scenario: Administrator removes an approved member

- **WHEN** the administrator removes an approved member
- **THEN** the member disappears from the roster and loses group access, while retaining access to their own rooms and games

#### Scenario: An unauthorized or stale removal cannot revoke membership

- **WHEN** an ordinary member requests a removal, the administrator targets their own account, or the administrator repeats a removal against an older membership after the player has rejoined
- **THEN** the current membership remains unchanged

#### Scenario: A removed player applies again

- **WHEN** a removed player requests to join again using the group code
- **THEN** the application is pending and access resumes only after the administrator approves it
