# classroom-compose Specification

## Purpose

The classroom Compose environment runs the Django application and supporting services with production settings while preserving the existing teaching workflow and database records.

## Requirements

### Requirement: Compose gates startup on service readiness

The Compose project SHALL run PostgreSQL, Redis, Django under Gunicorn, a Celery worker, a singleton Celery Beat, and cloudflared. PostgreSQL and Redis SHALL require authentication and SHALL NOT publish host ports. Django SHALL use production settings and SHALL run migrate followed by collectstatic before each Gunicorn start.

#### Scenario: Services start in dependency order
- **WHEN** PostgreSQL and Redis pass authenticated health checks and both website initialization commands succeed
- **THEN** Gunicorn starts and the website health check confirms that the application can use PostgreSQL and Redis
- **AND** only after the website is healthy do the worker, the single Beat instance, and the tunnel start

#### Scenario: A dependency is unavailable
- **WHEN** PostgreSQL or Redis fails its health check during Compose startup
- **THEN** website startup is blocked and the worker, Beat, and tunnel do not start

#### Scenario: Website initialization fails
- **WHEN** either migrate or collectstatic fails during website startup
- **THEN** the website exits unsuccessfully without starting Gunicorn and the worker, Beat, and tunnel do not start


<!-- @trace
source: classroom-compose
updated: 2026-12-07
code:
  - config/settings/prod.py
  - config/health.py
  - apps/chess/templatetags/__init__.py
  - config/health_probe.py
  - apps/chess/board.py
  - docs/classroom-compose.md
  - apps/chess/templates/chess/game_detail.html
  - config/settings/classroom.py
  - apps/chess/review.py
  - pyproject.toml
  - apps/accounts/tests.py
  - templates/account/login.html
  - docs/stockfish-concurrency-notes.md
  - scripts/classroom_import.py
  - apps/chess/tasks.py
  - scripts/setup_compose.py
  - apps/core/management/commands/import_classroom_sqlite.py
  - apps/accounts/templatetags/__init__.py
  - apps/core/management/commands/sync_classroom_site.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - config/settings/base.py
  - .dockerignore
  - upload_file_to_r2.py
  - apps/chess/gameplay.py
  - uv.lock
  - apps/chess/review_store.py
  - apps/chess/templatetags/chess_assets.py
  - apps/accounts/templatetags/account_login.py
  - config/settings/dev.py
  - config/urls.py
  - compose.yml
  - Dockerfile
tests:
  - apps/chess/test_moves.py
  - apps/core/test_classroom_health.py
  - tests/test_classroom_import.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - tests/test_compose_startup.py
  - apps/chess/test_computer_moves.py
  - tests/test_compose_setup.py
  - apps/chess/test_review_views.py
-->

---
### Requirement: Compose preserves data and protects credentials

Compose SHALL mount the same private named volume on the website and worker, outside static and media storage. Compose SHALL keep PostgreSQL records in a named volume and SHALL keep actual credentials in Git-ignored environment files without emitting values into generated build artifacts or operational logs. Setup SHALL reuse existing Tunnel, R2, and Resend settings, preserve existing deployment configuration, and generate missing Django, PostgreSQL, and Redis secrets only when safe to initialize. DATABASE_URL SHALL identify the same PostgreSQL user, password, and database accepted by the PostgreSQL service.

#### Scenario: First initialization and repeated setup
- **WHEN** the operator configures a new Compose project and runs the setup again
- **THEN** setup creates the missing secrets once and keeps the effective credentials stable on the next run

#### Scenario: Required configuration is missing or conflicts
- **WHEN** an external integration setting is missing or PostgreSQL already has data and its required credentials are missing or inconsistent
- **THEN** setup reports the affected setting names without values and stops before replacing configuration or data

#### Scenario: Compose stops and starts again
- **WHEN** the operator runs ordinary docker compose down and starts the same project again
- **THEN** the PostgreSQL volume is reused and previously verified records are still present
- **AND** a file written by the worker before shutdown remains readable by the web service


<!-- @trace
source: classroom-compose
updated: 2026-12-07
code:
  - config/settings/prod.py
  - config/health.py
  - apps/chess/templatetags/__init__.py
  - config/health_probe.py
  - apps/chess/board.py
  - docs/classroom-compose.md
  - apps/chess/templates/chess/game_detail.html
  - config/settings/classroom.py
  - apps/chess/review.py
  - pyproject.toml
  - apps/accounts/tests.py
  - templates/account/login.html
  - docs/stockfish-concurrency-notes.md
  - scripts/classroom_import.py
  - apps/chess/tasks.py
  - scripts/setup_compose.py
  - apps/core/management/commands/import_classroom_sqlite.py
  - apps/accounts/templatetags/__init__.py
  - apps/core/management/commands/sync_classroom_site.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - config/settings/base.py
  - .dockerignore
  - upload_file_to_r2.py
  - apps/chess/gameplay.py
  - uv.lock
  - apps/chess/review_store.py
  - apps/chess/templatetags/chess_assets.py
  - apps/accounts/templatetags/account_login.py
  - config/settings/dev.py
  - config/urls.py
  - compose.yml
  - Dockerfile
tests:
  - apps/chess/test_moves.py
  - apps/core/test_classroom_health.py
  - tests/test_classroom_import.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - tests/test_compose_startup.py
  - apps/chess/test_computer_moves.py
  - tests/test_compose_setup.py
  - apps/chess/test_review_views.py
-->

---
### Requirement: Existing SQLite data is imported and verified

The deployment SHALL provide a one-time import of the existing db.sqlite3. The operator SHALL inspect the SQLite source and PostgreSQL target, create and verify a target backup before writes for import, and verify record coverage, relationships, and subsequent inserts after import. The source database SHALL be retained.

#### Scenario: A compatible target is available
- **WHEN** preflight validates the source, establishes a compatible target baseline, and verifies a target backup
- **THEN** the import preserves the selected application records and relationships and reports reconciliation results before the environment is opened to traffic

#### Scenario: The target already contains application data or the import fails
- **WHEN** preflight finds an unexpected nonempty target or a write fails
- **THEN** the import stops without overwriting existing business records or leaving a partial import

#### Scenario: Database records refer to physical files
- **WHEN** file records are reconciled after import
- **THEN** the deployment report identifies R2 objects still in use and any existing local pictures or CSV files requiring separate handling


<!-- @trace
source: classroom-compose
updated: 2026-12-07
code:
  - config/settings/prod.py
  - config/health.py
  - apps/chess/templatetags/__init__.py
  - config/health_probe.py
  - apps/chess/board.py
  - docs/classroom-compose.md
  - apps/chess/templates/chess/game_detail.html
  - config/settings/classroom.py
  - apps/chess/review.py
  - pyproject.toml
  - apps/accounts/tests.py
  - templates/account/login.html
  - docs/stockfish-concurrency-notes.md
  - scripts/classroom_import.py
  - apps/chess/tasks.py
  - scripts/setup_compose.py
  - apps/core/management/commands/import_classroom_sqlite.py
  - apps/accounts/templatetags/__init__.py
  - apps/core/management/commands/sync_classroom_site.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - config/settings/base.py
  - .dockerignore
  - upload_file_to_r2.py
  - apps/chess/gameplay.py
  - uv.lock
  - apps/chess/review_store.py
  - apps/chess/templatetags/chess_assets.py
  - apps/accounts/templatetags/account_login.py
  - config/settings/dev.py
  - config/urls.py
  - compose.yml
  - Dockerfile
tests:
  - apps/chess/test_moves.py
  - apps/core/test_classroom_health.py
  - tests/test_classroom_import.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - tests/test_compose_startup.py
  - apps/chess/test_computer_moves.py
  - tests/test_compose_setup.py
  - apps/chess/test_review_views.py
-->

---
### Requirement: Public HTTPS and login work with production settings

The published application SHALL use the operator-configured public hostname with an HTTP origin on the web service. Without a configured hostname, Django SHALL allow local verification while an operator explicitly starts the existing connector to inspect the published route. Django SHALL allow that host, trust its HTTPS CSRF origin, recognize the trusted proxy's HTTPS header, and use secure cookies. Deployment SHALL check the Django Site and Google OAuth configuration. The regular login page SHALL remain available while Google OAuth is unconfigured.

#### Scenario: A visitor uses the published hostname
- **WHEN** the tunnel route is active and a visitor makes an HTTPS request to the operator-configured public hostname
- **THEN** the request reaches Django without redirect loops and the home page, login page, and static files respond successfully

#### Scenario: Google OAuth is unavailable
- **WHEN** a visitor opens the regular login page without usable Google OAuth configuration for the current Site
- **THEN** the regular login form renders successfully without an HTTP 500 response


<!-- @trace
source: classroom-compose
updated: 2026-12-07
code:
  - config/settings/prod.py
  - config/health.py
  - apps/chess/templatetags/__init__.py
  - config/health_probe.py
  - apps/chess/board.py
  - docs/classroom-compose.md
  - apps/chess/templates/chess/game_detail.html
  - config/settings/classroom.py
  - apps/chess/review.py
  - pyproject.toml
  - apps/accounts/tests.py
  - templates/account/login.html
  - docs/stockfish-concurrency-notes.md
  - scripts/classroom_import.py
  - apps/chess/tasks.py
  - scripts/setup_compose.py
  - apps/core/management/commands/import_classroom_sqlite.py
  - apps/accounts/templatetags/__init__.py
  - apps/core/management/commands/sync_classroom_site.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - config/settings/base.py
  - .dockerignore
  - upload_file_to_r2.py
  - apps/chess/gameplay.py
  - uv.lock
  - apps/chess/review_store.py
  - apps/chess/templatetags/chess_assets.py
  - apps/accounts/templatetags/account_login.py
  - config/settings/dev.py
  - config/urls.py
  - compose.yml
  - Dockerfile
tests:
  - apps/chess/test_moves.py
  - apps/core/test_classroom_health.py
  - tests/test_classroom_import.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - tests/test_compose_startup.py
  - apps/chess/test_computer_moves.py
  - tests/test_compose_setup.py
  - apps/chess/test_review_views.py
-->

---
### Requirement: Operations and verification are reproducible

The deployment SHALL document first setup, data import, service startup, status, and stop commands, and SHALL describe the difference between ordinary docker compose down and docker compose down -v. It SHALL preserve the existing single-container teaching entry point and identify which runtime checks were actually performed.

#### Scenario: An operator follows the runbook
- **WHEN** the operator prepares, starts, inspects, and stops the classroom environment
- **THEN** the runbook identifies the commands, observable health signals, and which volumes the two forms of down preserve or remove

#### Scenario: External verification cannot be completed
- **WHEN** Cloudflare HTTPS, a full Google OAuth login, or R2 upload cannot be exercised
- **THEN** the verification report names each untested item and its blocker without marking it passed

<!-- @trace
source: classroom-compose
updated: 2026-12-07
code:
  - config/settings/prod.py
  - config/health.py
  - apps/chess/templatetags/__init__.py
  - config/health_probe.py
  - apps/chess/board.py
  - docs/classroom-compose.md
  - apps/chess/templates/chess/game_detail.html
  - config/settings/classroom.py
  - apps/chess/review.py
  - pyproject.toml
  - apps/accounts/tests.py
  - templates/account/login.html
  - docs/stockfish-concurrency-notes.md
  - scripts/classroom_import.py
  - apps/chess/tasks.py
  - scripts/setup_compose.py
  - apps/core/management/commands/import_classroom_sqlite.py
  - apps/accounts/templatetags/__init__.py
  - apps/core/management/commands/sync_classroom_site.py
  - apps/chess/review_views.py
  - apps/chess/static/chess/js/game_review.js
  - config/settings/base.py
  - .dockerignore
  - upload_file_to_r2.py
  - apps/chess/gameplay.py
  - uv.lock
  - apps/chess/review_store.py
  - apps/chess/templatetags/chess_assets.py
  - apps/accounts/templatetags/account_login.py
  - config/settings/dev.py
  - config/urls.py
  - compose.yml
  - Dockerfile
tests:
  - apps/chess/test_moves.py
  - apps/core/test_classroom_health.py
  - tests/test_classroom_import.py
  - apps/chess/test_review_page.py
  - apps/chess/test_review_worker.py
  - tests/test_compose_startup.py
  - apps/chess/test_computer_moves.py
  - tests/test_compose_setup.py
  - apps/chess/test_review_views.py
-->