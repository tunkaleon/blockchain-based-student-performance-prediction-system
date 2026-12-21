"""Application factory: creates the Flask app and connects all components."""
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

load_dotenv(Path(__file__).parent.parent / ".env")

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///capstone.db"),
        RPC_URL=os.getenv("RPC_URL", ""),
        CONTRACT_ADDRESS=os.getenv("CONTRACT_ADDRESS", ""),
        CHAIN_ID=int(os.getenv("CHAIN_ID", "11155111")),
        EXPLORER_URL=os.getenv("EXPLORER_URL", "https://sepolia.etherscan.io"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)
    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("mysql"):
        # MySQL (XAMPP) closes idle connections: test each connection before use and renew it regularly
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True, "pool_recycle": 280}

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "main.login"

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from .routes import bp
    app.register_blueprint(bp)

    @app.context_processor
    def inject_chain_config():
        return {"chain_config": {
            "address": app.config["CONTRACT_ADDRESS"],
            "chainId": app.config["CHAIN_ID"],
            "explorer": app.config["EXPLORER_URL"],
        }}

    with app.app_context():
        db.create_all()
    return app
