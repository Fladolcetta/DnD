FROM ghcr.io/astral-sh/uv:0.13.13 AS uv

FROM python:3.13-slim

WORKDIR /dnd

# Keep the environment outside /dnd, which Compose mounts over
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"

COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock .python-version /dnd/
RUN uv sync --locked --no-dev --no-cache

COPY dnd/ /dnd/dnd/
COPY templates/ /dnd/templates/
COPY static/ /dnd/static/
COPY main.py /dnd/

EXPOSE 5000

CMD ["gunicorn", "main:app", "-b", "0.0.0.0:5000", "-w", "4", "--reload"]
