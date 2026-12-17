# public-chess-rules Specification

## Purpose

Give visitors a Traditional Chinese reference for the rules of standard chess that they can open directly from the public ChessOracle homepage.

## Requirements

### Requirement: The homepage links to public chess rules

The public homepage SHALL offer a link labeled “西洋棋規則講解” in its main action area. The linked rules page SHALL be readable without an account, including when directly opened, and SHALL provide a link back to the homepage.

#### Scenario: A signed-out visitor opens the rules

- **WHEN** a signed-out visitor follows the rules link from the homepage or opens the rules URL directly
- **THEN** the site serves the rules page without a sign-in redirect
- **AND** the visitor can return to the public homepage from the rules page


<!-- @trace
source: chess-replay-hints-and-rules
updated: 2026-12-17
code:
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/replay_board.html
  - apps/core/templates/core/chess_rules.html
  - apps/core/templates/core/home.html
  - apps/core/templates/core/partials/chess_rules_basics.html
  - apps/core/templates/core/partials/chess_rules_competition.html
  - apps/core/urls.py
tests:
  - apps/chess/test_computer_moves.py
  - apps/chess/test_game_detail.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_review_page.py
  - apps/core/test_chess_rules.py
-->

---
### Requirement: The rules explain standard chess in Traditional Chinese

The rules page SHALL provide a section index and a Traditional Chinese explanation of standard chess based on the linked FIDE Laws of Chess. It SHALL cover board setup and turns, every piece's moves and captures, check and legal responses, checkmate, castling, en passant, promotion, resignation, stalemate, dead positions, agreed draws, threefold and fivefold repetition, the fifty-move and seventy-five-move rules, and standard algebraic move notation. It SHALL explain the distinction between draws that must be claimed and automatic draws. It SHALL also explain formal competition procedures, including chess clocks, flag fall and its exception, touch-move, adjusting a piece, completing a move, illegal moves and position correction, recording moves, draw offers and claims, player conduct, and the arbiter's role. A reference section SHALL identify the supplementary FIDE rules for rapid and blitz chess, notation, accommodations, Chess960, adjournment, and quickplay finishes with links to the applicable official text. Board examples SHALL illustrate movement and special moves and provide text equivalents. The section index SHALL be keyboard operable and the content SHALL be readable on a narrow screen.

#### Scenario: A visitor learns special moves and draw conditions

- **WHEN** the visitor follows the section index to special moves or draws
- **THEN** the destination explains when castling, en passant, and promotion are legal with board examples and text equivalents
- **AND** the draws section distinguishes claimed threefold repetition and the fifty-move rule from automatic fivefold repetition and the seventy-five-move rule

#### Scenario: A visitor checks a formal competition procedure

- **WHEN** the visitor reads the competition section
- **THEN** the section explains clock operation, the outcome and exception for flag fall, touch-move, handling an illegal move, and how to use the arbiter
- **AND** the visitor can follow the official source for the competition rules and supplements

<!-- @trace
source: chess-replay-hints-and-rules
updated: 2026-12-17
code:
  - apps/chess/static/chess/css/game_review.css
  - apps/chess/static/chess/js/game_detail.js
  - apps/chess/static/chess/js/game_review.js
  - apps/chess/static/chess/js/group_game_replay.js
  - apps/chess/templates/chess/game_detail.html
  - apps/chess/templates/chess/group_game_replay.html
  - apps/chess/templates/chess/partials/replay_board.html
  - apps/core/templates/core/chess_rules.html
  - apps/core/templates/core/home.html
  - apps/core/templates/core/partials/chess_rules_basics.html
  - apps/core/templates/core/partials/chess_rules_competition.html
  - apps/core/urls.py
tests:
  - apps/chess/test_computer_moves.py
  - apps/chess/test_game_detail.cjs
  - apps/chess/test_group_game_replay.cjs
  - apps/chess/test_review_page.py
  - apps/core/test_chess_rules.py
-->