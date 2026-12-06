import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from django.conf import settings


class CeleryBootstrapTest(TestCase):
    def test_worker_loads_project_and_config_env_files_in_a_standalone_process(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / 'config'
            config.mkdir()
            (config / '__init__.py').touch()
            shutil.copyfile(settings.BASE_DIR / 'config/celery.py', config / 'celery.py')
            (root / '.env').write_text('REVIEW_TEST_BROKER=from-root\n', encoding='utf-8')
            (config / '.env').write_text(
                'DJANGO_SETTINGS_MODULE=worker_test_settings\n'
                'REVIEW_TEST_BROKER=from-config\nREVIEW_TEST_SIGNING=from-config\n',
                encoding='utf-8',
            )
            (root / 'worker_test_settings.py').write_text(
                "import os\nCELERY_WORKER_POOL = 'solo'\n"
                "assert os.environ['REVIEW_TEST_BROKER'] == 'from-root'\n"
                "assert os.environ['REVIEW_TEST_SIGNING'] == 'from-config'\n",
                encoding='utf-8',
            )
            env = os.environ.copy()
            for key in ('DJANGO_SETTINGS_MODULE', 'PYTHON_DOTENV_DISABLED',
                        'REVIEW_TEST_BROKER', 'REVIEW_TEST_SIGNING'):
                env.pop(key, None)
            result = subprocess.run(
                [sys.executable, '-c', 'from config.celery import app; assert app.conf.worker_pool == "solo"'],
                cwd=root, env=env, capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
