"""Inspect, back up, and import the classroom database from SQLite."""

import argparse
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT = 'classroom-compose'
IMPORT_MARKER = 'public.classroom_sqlite_import'
TARGET_INVENTORY = '''
    SELECT json_build_object(
        'database', current_database(),
        'user', current_user,
        'version', current_setting('server_version'),
        'relations', coalesce((
            SELECT json_agg(format('%I.%I', namespace.nspname, relation.relname)
                            ORDER BY namespace.nspname, relation.relname)
            FROM pg_class AS relation
            JOIN pg_namespace AS namespace ON namespace.oid = relation.relnamespace
            WHERE namespace.nspname !~ '^pg_'
              AND namespace.nspname <> 'information_schema'
        ), '[]'::json)
    );
'''


class ImportPreflightError(Exception):
    pass


@dataclass(frozen=True)
class SQLiteInventory:
    tables: dict[str, int]
    migrations: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class PostgresInventory:
    database: str
    user: str
    version: str
    relations: tuple[str, ...]


def inspect_sqlite(source):
    if not source.is_file():
        raise ImportPreflightError('SQLite source does not exist or is not a file.')
    try:
        uri = source.resolve().as_uri() + '?mode=ro'
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.execute('BEGIN')
            if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                raise ImportPreflightError('SQLite source did not pass its integrity check.')
            if db.execute('PRAGMA foreign_key_check').fetchone():
                raise ImportPreflightError('SQLite source contains foreign key violations.')
            names = db.execute('''
                SELECT name FROM sqlite_master
                WHERE type = 'table' AND substr(name, 1, 7) <> 'sqlite_'
                ORDER BY name
            ''')
            tables = {}
            for (name,) in names:
                identifier = '"' + name.replace('"', '""') + '"'
                tables[name] = db.execute(f'SELECT count(*) FROM {identifier}').fetchone()[0]
            if 'django_migrations' not in tables:
                raise ImportPreflightError('SQLite source has no django_migrations table.')
            migrations = tuple(db.execute('SELECT app, name FROM django_migrations ORDER BY app, name'))
    except sqlite3.Error:
        raise ImportPreflightError('Could not inspect SQLite source as a Django database.') from None
    return SQLiteInventory(tables, migrations)


def require_empty_target(inventory):
    if inventory.relations:
        raise ImportPreflightError('PostgreSQL target is not empty. Existing relations were preserved.')


@dataclass(frozen=True)
class PostgresTarget:
    root: Path
    project: str

    def compose(self, command, error, **options):
        if not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', self.project):
            raise ImportPreflightError('Invalid Docker Compose project name.')
        try:
            return subprocess.run(
                ['docker', 'compose', '--env-file', '.env.compose', '-p', self.project,
                 *command],
                cwd=self.root, check=True, stderr=subprocess.PIPE, **options,
            )
        except (OSError, subprocess.CalledProcessError):
            raise ImportPreflightError(error) from None

    def _run(self, command, error, **options):
        return self.compose(['exec', '-T', 'postgres', *command], error, **options)

    def inspect(self):
        result = self._run(
            ['sh', '-ec', 'export PGPASSWORD="$POSTGRES_PASSWORD"; '
             'exec psql -X -w -h postgres -U "$POSTGRES_USER" -d "$POSTGRES_DB" '
             '-At --set=ON_ERROR_STOP=1 -c "$1"', 'classroom-inspect', TARGET_INVENTORY],
            'Could not inspect the PostgreSQL target. Check that PostgreSQL is healthy.',
            stdout=subprocess.PIPE,
        )
        try:
            data = json.loads(result.stdout)
            return PostgresInventory(data['database'], data['user'], data['version'], tuple(data['relations']))
        except (KeyError, TypeError, ValueError):
            raise ImportPreflightError('PostgreSQL target returned an invalid inventory.') from None

    def backup(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        date = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        fd, filename = tempfile.mkstemp(dir=directory, prefix=f'postgres-{date}-', suffix='.dump')
        backup = Path(filename)
        try:
            with os.fdopen(fd, 'wb') as stream:
                self._run(
                    ['sh', '-ec', 'export PGPASSWORD="$POSTGRES_PASSWORD"; '
                     'exec pg_dump -w -h postgres -U "$POSTGRES_USER" '
                     '-d "$POSTGRES_DB" --format=custom'],
                    'Could not create PostgreSQL backup.', stdout=stream,
                )
            with backup.open('rb') as stream:
                self._run(
                    ['pg_restore', '--list'], 'Could not verify PostgreSQL backup.',
                    stdin=stream, stdout=subprocess.DEVNULL,
                )
        except BaseException:
            backup.unlink(missing_ok=True)
            raise
        return backup

    def import_snapshot(self, source, inventory):
        services = self.compose(
            ['ps', '--status', 'running', '--services'],
            'Could not verify that the application services are stopped.', stdout=subprocess.PIPE,
        ).stdout.splitlines()
        if set(services) & {b'web', b'worker', b'beat', b'tunnel'}:
            raise ImportPreflightError('Stop web, worker, beat, and tunnel before importing.')
        already_imported = IMPORT_MARKER in inventory.relations
        if not already_imported:
            require_empty_target(inventory)
        directory = self.root / '.classroom-data'
        directory.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory, prefix='sqlite-import-') as work:
            snapshot = Path(work) / 'snapshot.sqlite3'
            create_snapshot(source, snapshot)
            inspect_sqlite(snapshot)
            if not already_imported:
                backup = self.backup(directory / 'backups')
                print(f'Verified PostgreSQL backup: {backup.relative_to(self.root)}', flush=True)
            result = self.compose(
                ['run', '--rm', '--no-deps', '-T', '--volume', f'{snapshot.as_posix()}:/source.sqlite3:ro',
                 'web', 'python', 'manage.py', 'import_classroom_sqlite', '/source.sqlite3',
                 '--target-name', inventory.database, '--target-role', inventory.user],
                'SQLite import failed. Check the source migrations, constraints, and active schedules.',
                stdout=subprocess.PIPE,
            )
        return result.stdout.decode('utf-8', errors='replace')


def create_snapshot(source, snapshot):
    try:
        with closing(sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)) as original:
            with closing(sqlite3.connect(snapshot)) as copy:
                original.backup(copy)
    except sqlite3.Error:
        raise ImportPreflightError('Could not take a consistent SQLite snapshot.') from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('preflight', 'backup', 'import'))
    parser.add_argument('--source', type=Path, default=ROOT / 'db.sqlite3')
    parser.add_argument('--project-name', default=DEFAULT_PROJECT)
    args = parser.parse_args()

    try:
        source = inspect_sqlite(args.source)
        target = PostgresTarget(ROOT, args.project_name)
        inventory = target.inspect()
        print('SQLite source counts:')
        for table, count in source.tables.items():
            print(f'  {table}: {count}')
        print('SQLite applied migrations:')
        for app, name in source.migrations:
            print(f'  {app}.{name}')
        print(f'PostgreSQL: project={args.project_name} database={inventory.database} '
              f'role={inventory.user} version={inventory.version} relations={len(inventory.relations)}')
        if args.operation == 'import':
            print(target.import_snapshot(args.source, inventory), end='')
        else:
            require_empty_target(inventory)
        if args.operation == 'backup':
            backup = target.backup(ROOT / '.classroom-data' / 'backups')
            print(f'Verified PostgreSQL backup: {backup.relative_to(ROOT)}')
    except ImportPreflightError as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
