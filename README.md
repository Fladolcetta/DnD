# Dungeons and Dragons Character Helper

A fun little project to experiment with different technologies to learn web development. Using Dungeons and Dragons as a mechanism to show off the different technologies.

## Setup

You need [Homebrew](https://brew.sh) and Docker.

1.  Pull this repo.
2.  Open a terminal in the repo directory.
3.  Type `make setup`
4.  Type `make up`
5.  Open <http://localhost:8080>

Code changes reload while the app runs. Press Ctrl+C to stop it.

The app saves characters in `instance/dnd.sqlite3`. Set `DND_DATABASE` to use another file.

To print characters on the official 5e sheet, type `make sheet-pdf` once. It downloads the sheet from Wizards of the Coast, and the character sheet then shows a print button.

To run the app in Docker instead, type `make docker-up`, and `make docker-down` to stop it.

If the app can't write to a Docker volume from an older version, stop it and run this once:

```bash
docker compose run --rm --user root app chown -R 1000 /data
```

## Checks

- `make -j test`: run the linters and tests
- `make format`: fix formatting

## Features

- Dice Roller
- Character Generator
- Character Sheet: click to roll, save changes, level up, and print
- Race Details
- Class Details

## Dependencies

- Languages
  - Python: Backend
  - HTML: Templates
  - CSS: Style formatting
  - JavaScript: Browser interactions
- Development Tools
  - Docker: Runs hadolint, and optionally the app
  - uv: Python versions and packages
  - npm: Packages for the JavaScript linters
  - SQLite: Database storage of character info
  - GitHub Actions: For testing in PRs
- Python Packages
  - Flask: Python micro web framework
  - gunicorn: Python web server, used in Docker
  - pypdf: Fills in the official sheet
  - pytest: Unit testing tool
  - pytest-cov: Code coverage tool
- Linting
  - Ruff: Python linting and formatting
  - mypy: Python type checking
  - djLint: HTML template linting and formatting
  - ESLint: JavaScript linting
  - Prettier: Formatting for everything except Python and HTML templates
  - write-good: Markdown linting
  - hadolint: Dockerfile linting

## Acknowledgements

- Gary Gygax
- Reddit User Nevertras: For his HTML/CSS Character Sheet
- Stack Overflow Users
- Github Copilot
- ChatGPT

## Future Enhancements

- Improve style of pages
  - Dice with icons
  - Table page
  - Roll Check
