import os

from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

load_dotenv()

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
    app.url_map.strict_slashes = False

    app.config["HOST"] = os.getenv("INVENTORY_HOST", "0.0.0.0")
    app.config["PORT"] = int(os.getenv("INVENTORY_PORT", "8080"))

    db_user = os.getenv("INVENTORY_DB_USER")
    db_password = os.getenv("INVENTORY_DB_PASSWORD")
    db_host = os.getenv("INVENTORY_DB_HOST")
    db_port = os.getenv("INVENTORY_DB_PORT")
    db_name = os.getenv("INVENTORY_DB_NAME")

    if not all([db_user, db_password, db_host, db_port, db_name]):
        raise RuntimeError("Missing required inventory database environment variables")

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    from app.routes import movies_bp

    app.register_blueprint(movies_bp)

    with app.app_context():
        db.create_all()

    return app
