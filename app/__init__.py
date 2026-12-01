"""PawTrack application factory."""
import os

from flask import Flask, jsonify
<<<<<<< HEAD

from . import cache
from .cli import register_cli
=======
from . import cache
>>>>>>> 0f466a68e9cbe3ab34639f97986b3914522ef39d
from .config import config_by_name
from .errors import register_error_handlers
from .extensions import db

<<<<<<< HEAD

=======
>>>>>>> 0f466a68e9cbe3ab34639f97986b3914522ef39d
def create_app(config_name=None, overrides=None):
    config_name = config_name or os.environ.get("APP_ENV", "development")
    if config_name not in config_by_name:
        raise RuntimeError(f"Unknown APP_ENV '{config_name}'. Use one of {list(config_by_name)}.")

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    if overrides:
        app.config.update(overrides)
    app.url_map.strict_slashes = False

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and set it.")
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env and set it.")

    from . import models  # noqa: F401  (register tables on metadata)

    db.init_app(app)
    cache.init_app(app)
    register_error_handlers(app)
    register_cli(app)

<<<<<<< HEAD
    from .blueprints import animals, applications, auth, medical, shelters, users

    for module in (auth, users, shelters, animals, medical, applications):
=======
    # Each person adds their blueprint name to this import and to the tuple below.
    from .blueprints import auth, users, shelters, animals

    for module in (auth, users, shelters, animals):
    from .blueprints import auth, users, applications

    for module in (auth, users, applications):
>>>>>>> 0f466a68e9cbe3ab34639f97986b3914522ef39d
        app.register_blueprint(module.bp)

    @app.get("/api/v1/health")
    def health():
        return jsonify({"status": "ok"})

    return app
