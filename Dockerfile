FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.15-slim

WORKDIR /dnd

# Keep the environment outside /dnd, which Compose mounts over
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"

COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock .python-version /dnd/
RUN uv sync --locked --no-dev --no-cache

COPY dnd/ /dnd/dnd/

# A new volume mounted at /data copies this folder's owner
RUN useradd --uid 1000 dnd && install --directory --owner 1000 /data
ENV DND_DATABASE=/data/dnd.sqlite3
USER 1000

EXPOSE 5000

CMD ["gunicorn", "dnd.app:create_app()", "-b", "0.0.0.0:5000", "-w", "4", "--no-control-socket"]
