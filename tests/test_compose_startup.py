"""Docker integration checks for the Compose startup gates.

Run explicitly after building the web image and pulling PostgreSQL and Redis:
  python tests/test_compose_startup.py
"""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
TEST_ENV = """\
DJANGO_SECRET_KEY=compose-startup-test-only
POSTGRES_USER=classroom
POSTGRES_PASSWORD=test-postgres-only
POSTGRES_DB=classroom
DATABASE_URL=postgresql://classroom:test-postgres-only@postgres:5432/classroom
REDIS_PASSWORD=test-redis-only
R2_ACCOUNT_ID=example
R2_BUCKET_NAME=example
R2_ACCESS_KEY_ID=example
R2_SECRET_ACCESS_KEY=example
RESEND_API_KEY=example
RESEND_FROM_EMAIL=chess@example.test
CLOUDFLARE_TUNNEL_TOKEN=invalid-compose-test-token
"""

# The web entrypoint intercepts only the chosen management command. Compose
# still supplies the original web command and dependency conditions.
OVERRIDE = """\
services:
  tunnel:
    image: classroom-compose-django:local
    entrypoint: ["sh", "-c", "exit 92"]
    environment:
      TUNNEL_TOKEN: invalid-compose-test-token
"""
WEB_OVERRIDE = """\
  web:
    environment:
      FAIL_STARTUP_STEP: {step}
    entrypoint:
      - sh
      - -ec
      - |
        mkdir -p /tmp/compose-startup-test
        cat >/tmp/compose-startup-test/python <<'EOF'
        #!/bin/sh
        if [ "$$1" = manage.py ]; then
          printf 'startup-step:%s\\n' "$$2"
          if [ "$$2" = "$$FAIL_STARTUP_STEP" ]; then exit 97; fi
        fi
        exec /app/.venv/bin/python "$$@"
        EOF
        cat >/tmp/compose-startup-test/gunicorn <<'EOF'
        #!/bin/sh
        echo 'startup-step:gunicorn'
        exec /app/.venv/bin/gunicorn "$$@"
        EOF
        chmod +x /tmp/compose-startup-test/python /tmp/compose-startup-test/gunicorn
        export PATH="/tmp/compose-startup-test:$$PATH"
        exec "$$@"
      - compose-startup-test
"""
REDIS_OVERRIDE = """\
  redis:
    healthcheck:
      test: ["CMD-SHELL", "exit 1"]
      interval: 1s
      timeout: 1s
      retries: 2
"""


@unittest.skipUnless(__name__ == "__main__", "Run this file directly to exercise Docker Compose.")
class StartupFailureChecks(unittest.TestCase):
    def compose_project(self, extra_override):
        directory = tempfile.TemporaryDirectory(prefix="compose-startup-test-")
        self.addCleanup(directory.cleanup)
        directory = Path(directory.name)
        environment = directory / ".env"
        environment.write_text(TEST_ENV, encoding="utf-8")
        override = directory / "override.yml"
        override.write_text(OVERRIDE + extra_override, encoding="utf-8")
        name = f"classroom-startup-test-{uuid4().hex[:12]}"
        compose = [
            "docker", "compose", "--env-file", str(environment), "-p", name,
            "-f", str(ROOT / "compose.yml"), "-f", str(override), "--profile", "tunnel",
        ]
        self.addCleanup(self.remove_test_project, compose)
        return compose

    def remove_test_project(self, compose):
        # This command is scoped to the randomly generated project above.
        result = self.run_command(compose, "down", "--volumes")
        self.assertEqual(result.returncode, 0, "Could not remove disposable Compose project.")

    def run_command(self, command, *args):
        values = dict(line.split("=", 1) for line in TEST_ENV.splitlines())
        return subprocess.run(
            [*command, *args], cwd=ROOT, text=True, errors="replace",
            capture_output=True, timeout=100, check=False, env={**os.environ, **values},
        )

    def state(self, compose, service):
        ids = self.run_command(compose, "ps", "-aq", service)
        self.assertEqual(ids.returncode, 0, f"Could not find the {service} container.")
        if not ids.stdout.strip():
            return None
        state = self.run_command(["docker", "inspect"], "--format", "{{json .State}}", ids.stdout.strip())
        self.assertEqual(state.returncode, 0, f"Could not inspect {service} startup state.")
        return json.loads(state.stdout)

    def assert_never_started(self, compose, *services):
        for service in services:
            state = self.state(compose, service)
            if state is not None:
                self.assertTrue(state["StartedAt"].startswith("0001-01-01"), f"{service} started.")

    def start_expect_failure(self, compose):
        result = self.run_command(compose, "up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "60")
        self.assertNotEqual(result.returncode, 0, "Compose unexpectedly started successfully.")

    def assert_initialization_failure(self, step, expected_steps):
        compose = self.compose_project(WEB_OVERRIDE.format(step=step))
        self.start_expect_failure(compose)
        state = self.state(compose, "web")
        self.assertIsNotNone(state, "Compose failed before creating the website.")
        self.assertEqual((state["Status"], state["ExitCode"]), ("exited", 97))
        logs = self.run_command(compose, "logs", "--no-color", "web")
        self.assertEqual(logs.returncode, 0)
        observed = [
            line.split("startup-step:", 1)[1].strip()
            for line in logs.stdout.splitlines() if "startup-step:" in line
        ]
        self.assertEqual(observed, expected_steps)
        self.assert_never_started(compose, "worker", "beat", "tunnel")

    def test_migrate_failure_blocks_collectstatic_gunicorn_and_dependents(self):
        self.assert_initialization_failure("migrate", ["migrate"])

    def test_collectstatic_failure_blocks_gunicorn_and_dependents(self):
        self.assert_initialization_failure("collectstatic", ["migrate", "collectstatic"])

    def test_unhealthy_redis_blocks_website_and_dependents(self):
        compose = self.compose_project(REDIS_OVERRIDE)
        self.start_expect_failure(compose)
        redis = self.state(compose, "redis")
        self.assertIsNotNone(redis, "Compose failed before creating Redis.")
        self.assertEqual(redis["Health"]["Status"], "unhealthy")
        self.assert_never_started(compose, "web", "worker", "beat", "tunnel")

    def test_worker_consumes_default_and_chess_review_queues(self):
        compose = self.compose_project("")
        started = self.run_command(compose, "up", "-d", "--no-build", "--wait", "worker")
        self.assertEqual(started.returncode, 0, "Could not start the isolated Celery worker.")
        for _ in range(3):
            queues = self.run_command(compose, "exec", "-T", "worker", "celery", "-A", "config",
                                      "inspect", "--timeout=4", "--json", "active_queues")
            if queues.returncode == 0:
                break
        self.assertEqual(queues.returncode, 0, "Worker did not report its active queues.")
        consumers = json.loads(queues.stdout)
        self.assertEqual(len(consumers), 1)
        self.assertEqual({queue["name"] for queue in next(iter(consumers.values()))},
                         {"celery", "chess-review"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
