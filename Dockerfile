FROM python:3.13-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.12.10 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.dev \
    STOCKFISH_PATH=/usr/games/stockfish

RUN apt-get update \
    && apt-get install -y --no-install-recommends stockfish \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 django \
    && install -d -o django -g django /app /app/private-exports

WORKDIR /app
USER django

COPY --chown=django:django pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

COPY --chown=django:django manage.py ./
COPY --chown=django:django apps/ ./apps/
COPY --chown=django:django config/ ./config/
COPY --chown=django:django templates/ ./templates/

RUN DJANGO_SECRET_KEY=local-image-build \
    RESEND_API_KEY=unused \
    RESEND_FROM_EMAIL=chess@example.test \
    python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && exec python manage.py runserver 0.0.0.0:8000 --noreload"]
