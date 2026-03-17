import os
import logging

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from config import config_by_name

db = SQLAlchemy()
migrate = Migrate()
limiter = Limiter(key_func=get_remote_address)


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    logging.basicConfig(level=getattr(logging, app.config.get("LOG_LEVEL", "INFO")))

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app, origins=app.config["CORS_ORIGINS"])
    limiter.init_app(app)

    from app.api.auth import auth_bp
    from app.api.reports import reports_bp
    from app.api.datasets import datasets_bp
    from app.api.admin import admin_bp
    from app.api.workspaces import workspaces_bp

    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(reports_bp, url_prefix="/api/v1/reports")
    app.register_blueprint(datasets_bp, url_prefix="/api/v1/datasets")
    app.register_blueprint(admin_bp, url_prefix="/api/v1/admin")
    app.register_blueprint(workspaces_bp, url_prefix="/api/v1/workspaces")

    from app.middleware.auth_middleware import load_current_user

    app.before_request(load_current_user)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    return app
