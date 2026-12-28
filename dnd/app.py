"""The Flask app."""

from flask import Flask, render_template
from werkzeug.exceptions import BadRequest, HTTPException, NotFound

from dnd.routes import pages


def create_app() -> Flask:
    """Create the app."""
    app = Flask(__name__)
    app.register_blueprint(pages)
    app.register_error_handler(BadRequest, _show_error)
    app.register_error_handler(NotFound, _show_error)
    return app


def _show_error(error: HTTPException) -> tuple[str, int]:
    return render_template("error.html", error=error), error.code or 500
