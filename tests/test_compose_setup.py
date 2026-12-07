from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

from dotenv import dotenv_values

from scripts.setup_compose import SetupError, compose_values, prepare_env


class ComposeSetupTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / '.env'
        self.target = self.root / '.env.compose'
        self.source.write_text(
            'CLOUDFLARE_TUNNEL_TOKEN=example\n'
            'RESEND_API_KEY=test-key\n'
            "RESEND_FROM_EMAIL='Chess <chess@example.test>'\n"
            'R2_ACCOUNT_ID=test-account\nR2_BUCKET_NAME=test-bucket\n'
            'R2_ACCESS_KEY_ID=test-id\nR2_SECRET_ACCESS_KEY=test-secret\n',
            encoding='utf-8',
        )

    def test_new_setup_preserves_values_on_repeat(self):
        source = self.source.read_bytes()
        prepare_env(self.source, self.target, existing_database=False)
        first = self.target.read_bytes()
        prepare_env(self.source, self.target, existing_database=True)
        self.assertEqual(self.target.read_bytes(), first)
        self.assertEqual(self.source.read_bytes(), source)
        values = dotenv_values(self.target, interpolate=False)
        url = urlsplit(values['DATABASE_URL'])
        self.assertEqual((url.hostname, url.port), ('postgres', 5432))
        self.assertEqual(unquote(url.username), values['POSTGRES_USER'])
        self.assertEqual(unquote(url.password), values['POSTGRES_PASSWORD'])
        self.assertEqual(unquote(url.path[1:]), values['POSTGRES_DB'])
        self.assertEqual(values['CLOUDFLARE_TUNNEL_TOKEN'], 'example')
        self.assertNotEqual(values['REDIS_PASSWORD'], values['POSTGRES_PASSWORD'])

    def test_existing_passwords_are_retained_and_url_encoded(self):
        with self.source.open('a', encoding='utf-8') as source:
            source.write("POSTGRES_PASSWORD='a:/@#$ password'\nREDIS_PASSWORD=preserved\n")
        prepare_env(self.source, self.target, existing_database=True)
        values = compose_values(self.target)
        self.assertEqual(unquote(urlsplit(values['DATABASE_URL']).password), 'a:/@#$ password')
        self.assertEqual(values['REDIS_PASSWORD'], 'preserved')

    def test_compose_escaped_values_are_stable(self):
        with self.source.open('a', encoding='utf-8') as source:
            source.write('POSTGRES_PASSWORD="secret ${literal} $$ and \\\\path\\\\"\n')
        prepare_env(self.source, self.target, existing_database=False)
        expected = 'secret ${literal} $$ and \\path\\'
        values = compose_values(self.target)
        self.assertEqual(values['POSTGRES_PASSWORD'], expected)
        self.assertEqual(unquote(urlsplit(values['DATABASE_URL']).password), expected)
        self.assertFalse(prepare_env(self.source, self.target, existing_database=True))

    def test_incomplete_config_fails_without_printing_secrets(self):
        self.source.write_text('R2_ACCESS_KEY_ID=private-placeholder\n', encoding='utf-8')
        output = StringIO()
        with redirect_stdout(output), self.assertRaisesRegex(SetupError, 'R2_BUCKET_NAME'):
            prepare_env(self.source, self.target, existing_database=False)
        self.assertFalse(self.target.exists())
        self.assertNotIn('private-placeholder', output.getvalue())

    def test_existing_database_without_password_is_preserved(self):
        with self.assertRaisesRegex(SetupError, 'POSTGRES_PASSWORD'):
            prepare_env(self.source, self.target, existing_database=True)
        self.assertFalse(self.target.exists())

    def test_inconsistent_database_url_is_preserved_and_rejected(self):
        first = b"DATABASE_URL='postgresql://user:old@postgres:5432/db'\n"
        self.target.write_bytes(first)
        with self.assertRaisesRegex(SetupError, 'DATABASE_URL'):
            prepare_env(self.source, self.target, existing_database=False)
        self.assertEqual(self.target.read_bytes(), first)
