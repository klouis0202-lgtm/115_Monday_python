from contextlib import closing
from copy import deepcopy
from hashlib import file_digest
from io import StringIO
import json
from pathlib import Path
import shutil
import tempfile

from django.conf import settings
from django.contrib.sites.models import Site
from django.core.management import BaseCommand, CommandError, call_command
from django.db import DatabaseError, connection, connections, transaction
from django.db.migrations.recorder import MigrationRecorder
from django_celery_beat.models import PeriodicTask


SOURCE_ALIAS = 'classroom_sqlite'
MARKER = 'classroom_sqlite_import'
MIGRATIONS_TABLE = 'django_migrations'


class Command(BaseCommand):
    help = 'Load a verified SQLite snapshot into a fresh classroom PostgreSQL database.'
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument('snapshot', type=Path)
        parser.add_argument('--target-name', required=True)
        parser.add_argument('--target-role', required=True)

    def handle(self, snapshot, target_name, target_role, **options):
        if settings.SETTINGS_MODULE != 'config.settings.classroom' or connection.vendor != 'postgresql':
            raise CommandError('The import requires the classroom PostgreSQL settings.')

        with snapshot.open('rb') as stream:
            digest = file_digest(stream, 'sha256').hexdigest()
        try:
            with transaction.atomic():
                self.import_database(snapshot, digest, target_name, target_role)
        except DatabaseError:
            raise CommandError('PostgreSQL rejected the import. No partial data was committed.') from None

    def import_database(self, snapshot, digest, target_name, target_role):
        with connection.cursor() as cursor:
            cursor.execute('SELECT current_database(), current_user')
            if cursor.fetchone() != (target_name, target_role):
                raise CommandError('PostgreSQL connection does not match the inspected import target.')
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext('classroom-compose-sqlite-import'))")
            cursor.execute('''
                SELECT namespace.nspname, relation.relname
                FROM pg_class AS relation
                JOIN pg_namespace AS namespace ON namespace.oid = relation.relnamespace
                WHERE namespace.nspname !~ '^pg_' AND namespace.nspname <> 'information_schema'
            ''')
            relations = set(cursor.fetchall())
            if ('public', MARKER) in relations:
                cursor.execute(f'SELECT source_sha256 FROM public.{MARKER} WHERE singleton')
                if cursor.fetchone() != (digest,):
                    raise CommandError('This target already contains an import from a different snapshot.')
                self.stdout.write('This SQLite snapshot was already imported. Existing records were preserved.')
                return
            if relations:
                raise CommandError('PostgreSQL target is not empty. Existing relations were preserved.')

        # Claim the fresh schema before migrating. A concurrent initializer that
        # already created this table causes the import to roll back here.
        with connection.schema_editor() as editor:
            editor.create_model(MigrationRecorder.Migration)

        with tempfile.TemporaryDirectory(prefix='classroom-import-') as directory:
            work = Path(directory)
            source = work / 'source.sqlite3'
            shutil.copyfile(snapshot, source)
            source_config = deepcopy(connections.databases['default'])
            source_config.update(ENGINE='django.db.backends.sqlite3', NAME=source, OPTIONS={}, CONN_MAX_AGE=0)
            connections.databases[SOURCE_ALIAS] = source_config
            with closing(connections[SOURCE_ALIAS]):
                self.copy_django_data(work)

        site = Site.objects.filter(pk=settings.SITE_ID).first()
        if site is None:
            raise CommandError('The configured Django Site is missing from the SQLite source.')
        site.domain = settings.ALLOWED_HOSTS[0]
        site.save(update_fields=['domain'])
        with connection.cursor() as cursor:
            cursor.execute(f'''
                CREATE TABLE public.{MARKER} (
                    singleton boolean PRIMARY KEY CHECK (singleton),
                    source_sha256 varchar(64) NOT NULL
                )
            ''')
            cursor.execute(f'INSERT INTO public.{MARKER} VALUES (true, %s)', [digest])

    def copy_django_data(self, work):
        call_command('migrate', database=SOURCE_ALIAS, interactive=False, verbosity=0)
        if PeriodicTask.objects.using(SOURCE_ALIAS).filter(enabled=True).exists():
            raise CommandError('SQLite contains active periodic tasks. Review the schedule before import.')
        fixture = work / 'records.json'
        call_command('dumpdata', database=SOURCE_ALIAS, use_base_manager=True, output=fixture, verbosity=0)
        call_command('migrate', interactive=False, verbosity=0)

        source_tables = set(connections[SOURCE_ALIAS].introspection.table_names())
        if source_tables != set(connection.introspection.table_names()):
            raise CommandError('The migrated SQLite and PostgreSQL schemas have different tables.')
        records = sorted(source_tables - {MIGRATIONS_TABLE})
        with connection.cursor() as cursor:
            # Only tables just created by migrate in this transaction are eligible.
            names = ', '.join(connection.ops.quote_name(table) for table in records)
            cursor.execute(f'TRUNCATE TABLE {names}')
            cursor.execute('SET CONSTRAINTS ALL DEFERRED')
        try:
            call_command('loaddata', str(fixture), verbosity=0)
        except (CommandError, DatabaseError) as error:
            cause = error.__cause__
            state = getattr(cause, 'sqlstate', None)
            constraint = getattr(getattr(cause, 'diag', None), 'constraint_name', None)
            code = f' (SQLSTATE {state}, constraint {constraint or "unknown"})' if state else ''
            raise CommandError(f'Could not load SQLite records into the PostgreSQL schema{code}.') from None

        copied = StringIO()
        call_command('dumpdata', use_base_manager=True, stdout=copied, verbosity=0)
        with fixture.open(encoding='utf-8') as original:
            if json.load(original) != json.loads(copied.getvalue()):
                raise CommandError('Imported Django records do not match the SQLite snapshot.')
        with connections[SOURCE_ALIAS].cursor() as source, connection.cursor() as target:
            for table in records:
                query = f'SELECT count(*) FROM {connection.ops.quote_name(table)}'
                source.execute(query)
                target.execute(query)
                count = target.fetchone()[0]
                if source.fetchone()[0] != count:
                    raise CommandError('An imported table did not match its SQLite record count.')
                self.stdout.write(f'  {table}: {count}')
