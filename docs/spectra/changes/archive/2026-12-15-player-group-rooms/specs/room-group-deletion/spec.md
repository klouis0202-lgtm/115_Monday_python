## ADDED Requirements

### Requirement: Group pages scope room deletion to the current group

The group page SHALL offer only rooms owned by the group administrator within the current group for room deletion. The group-scoped deletion endpoint SHALL verify the authenticated administrator, room ownership and room group before deleting. Requests targeting rooms outside the current group or owned by someone else SHALL return 404. My Rooms SHALL continue to allow the user to delete their own rooms across groups and without a group.

#### Scenario: Group room deletion lists only the administrator's rooms in that group

- **WHEN** an administrator opens room deletion from a group page
- **THEN** the choices contain only their rooms in the current group

#### Scenario: Group room deletion rejects rooms from other scopes

- **WHEN** a group-scoped request targets a room in another group, an ungrouped room, or a room owned by another player
- **THEN** the endpoint returns 404 and leaves the room unchanged
