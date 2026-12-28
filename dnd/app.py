"""The Flask app."""

from flask import Flask, abort, render_template, request
from werkzeug.exceptions import BadRequest, Forbidden, HTTPException, NotFound

from dnd.routes import pages


def create_app() -> Flask:
    """Create the app."""
    app = Flask(__name__)
    app.register_blueprint(pages)
    app.before_request(_reject_other_sites)
    app.register_error_handler(BadRequest, _show_error)
    app.register_error_handler(Forbidden, _show_error)
    app.register_error_handler(NotFound, _show_error)
    return app


def _reject_other_sites() -> None:
    """Stop a page on another site from changing characters. Tools such as curl don't send the header."""
    is_from_this_site = request.headers.get("Sec-Fetch-Site", "none") in {"same-origin", "none"}
    if request.method == "POST" and not is_from_this_site:
        abort(403, "Forms can only be sent from this site.")


def _show_error(error: HTTPException) -> tuple[str, int]:
    return render_template("error.html", error=error), error.code or 500
