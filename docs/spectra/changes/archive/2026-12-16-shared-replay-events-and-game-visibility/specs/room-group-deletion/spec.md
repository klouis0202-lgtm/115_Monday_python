## MODIFIED Requirements

### Requirement: Users can select and confirm deletion

The system SHALL provide delete-room and delete-group controls next to the create-room action on both room-list surfaces. Each control SHALL allow selection of one owned target. The current group SHALL be preselected on its detail page. Controls SHALL have a white background and turn red on pointer hover. Before deletion the system SHALL display the selected name and its consequences and request confirmation. Cancellation SHALL leave data unchanged.

#### Scenario: Cancel deletion

- **WHEN** the user cancels the confirmation for a selected target
- **THEN** no deletion request is sent and the target remains available

#### Scenario: Confirm a room deletion

- **WHEN** the user confirms deletion of an owned room
- **THEN** the room list refreshes without the room, which is excluded from both private and group lists and room search
- **AND** the room, its games, game analysis, and room trials remain stored
- **AND** the deleted room and its contents are unavailable through player-facing lists and direct URLs, including shared games and room trial history

#### Scenario: Confirm a group deletion

- **WHEN** the user confirms deletion of an owned group
- **THEN** the group is deleted and its rooms remain with no group
- **AND** if viewing that group, the user returns to the group list
