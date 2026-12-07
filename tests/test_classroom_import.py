from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.classroom_import import (
    ImportPreflightError,
    PostgresInventory,
    PostgresTarget,
    inspect_sqlite,
    require_empty_target,
)


class SQLiteInventoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / 'source.sqlite3'

    def test_inventory_counts_records_and_lists_migrations_without_writing(self):
        with closing(sqlite3.connect(self.source)) as db:
            db.executescript('''
                CREATE TABLE django_migrations(app TEXT, name TEXT);
                INSERT INTO django_migrations VALUES ('auth', '0001_initial');
                CREATE TABLE games(id INTEGER PRIMARY KEY);
                INSERT INTO games VALUES (1), (2);
            ''')
        original = self.source.read_bytes()
        inventory = inspect_sqlite(self.source)
        self.assertEqual(inventory.tables, {'django_migrations': 1, 'games': 2})
        self.assertEqual(inventory.migrations, (('auth', '0001_initial'),))
        self.assertEqual(self.source.read_bytes(), original)

    def test_missing_source_does_not_create_database(self):
        with self.assertRaisesRegex(ImportPreflightError, 'SQLite source'):
            inspect_sqlite(self.source)
        self.assertFalse(self.source.exists())

    def test_source_foreign_key_violations_prevent_import(self):
        with closing(sqlite3.connect(self.source)) as db:
            db.executescript('''
                CREATE TABLE django_migrations(app TEXT, name TEXT);
                CREATE TABLE parent(id INTEGER PRIMARY KEY);
                CREATE TABLE child(parent_id INTEGER REFERENCES parent);
                INSERT INTO child VALUES (42);
            ''')
        with self.assertRaisesRegex(ImportPreflightError, 'foreign key'):
            inspect_sqlite(self.source)


class PostgresInventoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.target = PostgresTarget(self.root, 'classroom-compose-check')

    def test_target_reports_database_role_and_version(self):
        payload = b'{"database":"classroom","user":"classroom","version":"17.2","relations":[]}'
        with patch('scripts.classroom_import.subprocess.run', return_value=subprocess.CompletedProcess([], 0, payload)):
            inventory = self.target.inspect()
        self.assertEqual((inventory.database, inventory.user, inventory.version), ('classroom', 'classroom', '17.2'))
        require_empty_target(inventory)

    def test_preflight_rejects_nonempty_target(self):
        inventory = PostgresInventory('classroom', 'classroom', '17.2', ('public.auth_user',))
        with self.assertRaisesRegex(ImportPreflightError, 'not empty'):
            require_empty_target(inventory)

    def test_valid_backup_is_binary_and_retained_after_verification(self):
        archive = b'PGDMP\x00\x00\xff'

        def run(args, **options):
            if 'pg_dump' in args[-1]:
                options['stdout'].write(archive)
            else:
                self.assertEqual(options['stdin'].read(), archive)
            return subprocess.CompletedProcess(args, 0, b'')

        with patch('scripts.classroom_import.subprocess.run', side_effect=run):
            backup = self.target.backup(self.root / 'backups')
        self.assertEqual(backup.read_bytes(), archive)

    def test_invalid_backup_is_removed_and_error_omits_child_output(self):
        with patch('scripts.classroom_import.subprocess.run', side_effect=[
            subprocess.CompletedProcess([], 0),
            subprocess.CalledProcessError(1, [], stderr=b'sensitive test output'),
        ]):
            with self.assertRaisesRegex(ImportPreflightError, '^Could not verify PostgreSQL backup\\.$'):
                self.target.backup(self.root / 'backups')
        self.assertEqual(list((self.root / 'backups').iterdir()), [])
