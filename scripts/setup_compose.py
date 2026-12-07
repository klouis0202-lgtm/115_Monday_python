"""Prepare the Git-ignored environment for the classroom Compose project."""

import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
from urllib.parse import quote, unquote, urlsplit

from dotenv import dotenv_values
from dotenv.parser import parse_stream


EXTERNAL_KEYS = (
    'CLOUDFLARE_TUNNEL_TOKEN', 'RESEND_API_KEY', 'RESEND_FROM_EMAIL',
    'R2_ACCOUNT_ID', 'R2_BUCKET_NAME', 'R2_ACCESS_KEY_ID', 'R2_SECRET_ACCESS_KEY',
)
SECRET_KEYS = ('DJANGO_SECRET_KEY', 'POSTGRES_PASSWORD', 'REDIS_PASSWORD')
DEFAULTS = {'POSTGRES_USER': 'classroom', 'POSTGRES_DB': 'classroom'}


class SetupError(Exception):
    pass


def validate_database_url(url, values):
    try:
        parsed = urlsplit(url)
        matches = (
            parsed.scheme in ('postgres', 'postgresql')
            and parsed.hostname == 'postgres'
            and parsed.port in (None, 5432)
            and unquote(parsed.username or '') == values['POSTGRES_USER']
            and unquote(parsed.password or '') == values['POSTGRES_PASSWORD']
            and unquote(parsed.path[1:]) == values['POSTGRES_DB']
            and not parsed.fragment
        )
    except ValueError:
        matches = False
    if not matches:
        raise SetupError('DATABASE_URL does not match the Compose PostgreSQL settings.')


def compose_values(path):
    if not path.exists():
        return {}
    values = {}
    with path.open(encoding='utf-8-sig') as stream:
        for row in parse_stream(stream):
            if row.error:
                raise SetupError('Invalid environment syntax in .env.compose.')
            if row.key is not None and row.value is not None:
                raw = row.original.string.partition('=')[2].lstrip()
                # Compose expands doubled dollars except inside literal single quotes.
                values[row.key] = row.value if raw.startswith("'") else row.value.replace('$$', '$')
    return values


def prepare_env(source, target, *, existing_database):
    source_values = dotenv_values(source, encoding='utf-8-sig', interpolate=False)
    target_values = compose_values(target)
    values = {
        key: target_values.get(key) or source_values.get(key)
        for key in (*EXTERNAL_KEYS, *SECRET_KEYS, *DEFAULTS, 'DATABASE_URL')
    }
    missing = [key for key in EXTERNAL_KEYS if not values[key]]
    if existing_database and not values['POSTGRES_PASSWORD']:
        missing.append('POSTGRES_PASSWORD')
    if missing:
        raise SetupError('Missing required settings: ' + ', '.join(missing))

    for key, default in DEFAULTS.items():
        values[key] = values[key] or default
    for key in SECRET_KEYS:
        values[key] = values[key] or secrets.token_urlsafe(48)

    if values['DATABASE_URL']:
        validate_database_url(values['DATABASE_URL'], values)
    else:
        user, password, db = (
            quote(values[key], safe='') for key in ('POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_DB')
        )
        values['DATABASE_URL'] = f'postgresql://{user}:{password}@postgres:5432/{db}'

    if any(char in value for value in values.values() for char in '\r\n\x00'):
        raise SetupError('Compose settings must be single-line values without NUL characters.')
    new_keys = [key for key in values if not target_values.get(key)]
    if not new_keys:
        return False

    original = target.read_bytes() if target.exists() else b''
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=target.name + '.', delete=False) as output:
        temporary = Path(output.name)
        output.write(original)
        if original and not original.endswith(b'\n'):
            output.write(b'\n')
        for key in new_keys:
            value = json.dumps(values[key].replace('$', '$$'), ensure_ascii=False)
            output.write(f'{key}={value}\n'.encode('utf-8'))
    try:
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return True


def postgres_volume_exists():
    try:
        result = subprocess.run(['docker', 'volume', 'ls', '--format', '{{.Name}}'],
                                capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        raise SetupError('Could not check Docker volumes. Start Docker Desktop and retry.') from None
    return 'classroom-compose_postgres-data' in result.stdout.splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    target = root / '.env.compose'
    lock = target.with_suffix('.compose.lock')
    try:
        with lock.open('x'):
            pass
    except FileExistsError:
        parser.exit(1, 'Another Compose setup is running or left .env.compose.lock.\n')
    try:
        changed = prepare_env(root / '.env', target, existing_database=postgres_volume_exists())
    except SetupError as error:
        parser.exit(1, f'{error}\n')
    finally:
        lock.unlink()
    print('Compose environment prepared.' if changed else 'Existing Compose environment verified.')


if __name__ == '__main__':
    main()
