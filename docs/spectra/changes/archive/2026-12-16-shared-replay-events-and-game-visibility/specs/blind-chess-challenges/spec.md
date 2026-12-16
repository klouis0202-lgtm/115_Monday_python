## ADDED Requirements

### Requirement: Oracle Trial lists filter by creation date and show timestamps

Room, personal history, and group Oracle Trial lists SHALL provide a creation date filter based on Asia/Taipei. The filter SHALL be applied before the list limit. Each listed trial SHALL show its local creation date and time before opening. Group lists SHALL continue showing the reveal deadline.

#### Scenario: Find a trial on its Taipei creation date

- **GIVEN** a trial is created at 16:30 UTC on December 15
- **WHEN** an authorized user selects December 16
- **THEN** the trial appears with a creation time of 00:30 in Taipei
- **AND** filtering by December 15 excludes that trial

### Requirement: Oracle Trial hosts can permanently delete their trials

An eligible host SHALL be able to permanently delete a solo or group trial via a CSRF-protected POST after viewing the trial name and deletion consequences. This SHALL remove its questions and answers, including stored scores. It SHALL preserve source games and shared analysis resources. The deletion flow SHALL reject non-hosts and SHALL enforce room or group access where applicable.

#### Scenario: Host permanently deletes a trial

- **WHEN** the host confirms deletion of a trial with saved answers
- **THEN** the trial, questions, and answers are removed from storage
- **AND** the trial disappears from lists and its existing play, answer, and history URLs return 404
- **AND** other trials and source games remain available

#### Scenario: A participant cannot delete the host's trial

- **WHEN** an authorized participant who is not the host attempts to delete the trial
- **THEN** the response is 404 and the trial remains available
