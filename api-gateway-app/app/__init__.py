import os

from dotenv import load_dotenv
from flask import Flask

load_dotenv()


def create_app():
    app = Flask(__name__)
    app.url_map.strict_slashes = False

    app.config["HOST"] = os.getenv("GATEWAY_HOST", "0.0.0.0")
    app.config["PORT"] = int(os.getenv("GATEWAY_PORT", "8080"))

    from app.routes import gateway_bp

    app.register_blueprint(gateway_bp)

    return app
