## ADDED Requirements

### Requirement: Oracle Trials provide return links to rooms and eligible groups

Personal and multiplayer trial entry, play, results, and personal-history views SHALL offer a link labeled 我的房間 to the signed-in player's room list. A trial bound to a room SHALL provide a 回到房間 link to that room's detail when the viewer can access it. A multiplayer trial SHALL offer 回到群組 to viewers who currently have access to its group.

#### Scenario: A player opens a personal trial

- **WHEN** a player opens a personal trial linked to their room
- **THEN** the player SHALL be able to return directly to that room's detail and to their room list
- **WHEN** a player opens a personal trial with no linked room
- **THEN** the player SHALL be able to open their room list

#### Scenario: An eligible member opens a multiplayer trial

- **WHEN** a current group member opens the multiplayer trial list, an authorized trial, or its result
- **THEN** 我的房間 SHALL open the player's room list and 回到群組 SHALL open that group's detail

#### Scenario: A former member opens their personal trial history

- **WHEN** a former group member opens a past multiplayer result through authorized personal history
- **THEN** the player SHALL have a link to their room list
- **AND** the view SHALL omit the group return link

#### Scenario: A player returns after submitting an answer

- **WHEN** a player submits an answer, follows a return link, and reopens the same eligible trial
- **THEN** the submitted answer SHALL still be recorded
