FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AXIOM_DATABASE=/app/data/axiom.sqlite \
    AXIOM_COOKIE_SECURE=true

WORKDIR /app

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 axiom \
    && useradd --uid 10001 --gid axiom --no-create-home axiom \
    && mkdir /app/data \
    && chown axiom:axiom /app/data

COPY --chown=axiom:axiom backend ./backend
COPY --chown=axiom:axiom docs ./docs

USER axiom
EXPOSE 8000
CMD ["sh", "-c", "exec python -m uvicorn backend.axiom.main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --workers 1"]
