"""Flask application factory and presentation-tier entry point."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from lib.db import check_connection
from lib.exceptions import DatabaseConnectionError, DatabaseError
from src.presenters.formatters import fmt_date, fmt_num, fmt_weight
from src.routes.auth_routes import auth_bp
from src.routes.exercise_routes import exercise_bp
from src.routes.main_routes import main_bp
from src.routes.pr_routes import pr_bp
from src.routes.program_routes import program_bp
from src.routes.report_routes import report_bp
from src.routes.workout_routes import workout_bp

load_dotenv(override=False)


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask 3 application instance."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config["SECRET_KEY"] = os.getenv(
        "FLASK_SECRET_KEY", "dev-workout-tracker-secret-key"
    )
    if test_config:
        app.config.update(test_config)

    # Register modular blueprints and shared template formatters.
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(exercise_bp)
    app.register_blueprint(program_bp)
    app.register_blueprint(workout_bp)
    app.register_blueprint(pr_bp)
    app.register_blueprint(report_bp)
    app.jinja_env.globals.update(
        fmt_date=fmt_date,
        fmt_num=fmt_num,
        fmt_weight=fmt_weight,
    )

    @app.after_request
    def _prevent_stale_page_cache(response):
        """Prevent browser back/forward cache from showing deleted workouts or stale PRs."""
        if not request.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.route("/health")
    def health():
        """Health probe verifying database connectivity without exposing secrets."""
        try:
            ok = check_connection()
            return jsonify({"status": "ok", "database": ok}), 200
        except DatabaseConnectionError as err:
            return jsonify({"status": "degraded", "error": str(err)}), 503

    @app.errorhandler(DatabaseConnectionError)
    def handle_db_connection_error(err: DatabaseConnectionError):
        """Render a clear high-contrast error screen when MySQL is unreachable."""
        return render_template("errors/db_error.html", error_message=str(err)), 503

    @app.errorhandler(DatabaseError)
    def handle_db_error(err: DatabaseError):
        """Render a clean database error screen for unexpected SQL failures."""
        return render_template("errors/db_error.html", error_message=str(err)), 500

    @app.errorhandler(404)
    def handle_not_found(_err):
        """Render a friendly 404 page."""
        return render_template("errors/404.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", os.getenv("APP_PORT", "5050")))
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
