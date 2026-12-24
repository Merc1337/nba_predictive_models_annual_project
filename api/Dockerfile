FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MPLCONFIGDIR=/tmp/matplotlib

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 nba \
    && useradd --uid 10001 --gid nba --create-home --shell /usr/sbin/nologin nba

WORKDIR /srv/api
COPY requirements.txt requirements-init.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY --chown=10001:10001 alembic.ini ./
COPY --chown=10001:10001 migrations/ ./migrations/
COPY --chown=10001:10001 app/ ./app/
COPY --chown=10001:10001 artifacts/model.cbm ./artifacts/model.cbm

USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
