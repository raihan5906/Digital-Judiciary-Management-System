import os
from flask import Flask, render_template, session
from .config import Config
from .db import close_db

def create_app(test_config=None):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    # Ensure uploads directory exists
    os.makedirs(app.config.get("UPLOAD_FOLDER", "uploads"), exist_ok=True)

    # Database connection teardown
    app.teardown_appcontext(close_db)

    # Register Blueprints
    from .blueprints.public import public_bp
    from .blueprints.auth import auth_bp
    from .blueprints.dashboard import dashboard_bp
    from .blueprints.cases import cases_bp
    from .blueprints.hearings import hearings_bp
    from .blueprints.orders import orders_bp
    from .blueprints.evidence import evidence_bp
    from .blueprints.reports import reports_bp
    from .blueprints.admin import admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(cases_bp)
    app.register_blueprint(hearings_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(evidence_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_user():
        return {
            "current_user_id": session.get("user_id"),
            "current_username": session.get("username"),
            "current_full_name": session.get("full_name"),
            "current_role": session.get("role_name", "").upper(),
            "app_title": "Digital Judiciary Case Management and Court Record Database System"
        }

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    return app
