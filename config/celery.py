# config/celery.py
import os
from pathlib import Path

from celery import Celery
from dotenv import load_dotenv


config_dir = Path(__file__).resolve().parent
load_dotenv(config_dir.parent / ".env")
load_dotenv(config_dir / ".env")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
