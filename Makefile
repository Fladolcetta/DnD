# Fail when uv.lock is out of date instead of updating it
export UV_LOCKED := 1

HADOLINT_IMAGE := hadolint/hadolint:v2.18.0

# The template rewrite replaces these, so leave their formatting alone
OLD_TEMPLATES := create.html,character_sheet.html

LINTERS := ruff ruff-format mypy djlint djlint-format eslint prettier write-good hadolint compose-config

.PHONY: setup up docker-up docker-down test pytest coverage lint format $(LINTERS)

setup:
	command -v uv >/dev/null || brew install uv
	command -v npm >/dev/null || brew install node
	uv sync
	npm ci

up:
	uv run flask --app dnd.app run --debug --port 8080

docker-up:
	docker compose up --build --detach
	@echo "Running at http://localhost:8080"

docker-down:
	docker compose down

# Run with `make -j test` to run every check in parallel
test: lint pytest

pytest:
	uv run pytest --cov=dnd

coverage:
	uv run pytest --cov=dnd --cov-report=html

lint: $(LINTERS)

ruff:
	uv run ruff check

ruff-format:
	uv run ruff format --check

mypy:
	uv run mypy

djlint:
	uv run djlint dnd/templates --lint

djlint-format:
	uv run djlint dnd/templates --check --extend-exclude $(OLD_TEMPLATES)

eslint:
	npx eslint dnd/static

prettier:
	npx prettier --check .

write-good:
	npx write-good README.md

hadolint:
	docker run --rm --interactive $(HADOLINT_IMAGE) < Dockerfile

compose-config:
	docker compose config --quiet

format:
	uv run ruff check --fix
	uv run ruff format
	uv run djlint dnd/templates --reformat --warn --quiet --extend-exclude $(OLD_TEMPLATES)
	npx prettier --write .
