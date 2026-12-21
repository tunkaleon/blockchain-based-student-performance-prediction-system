import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app, db                    # noqa: E402
from app.models import User                       # noqa: E402

ADMIN_WALLET = "0x" + "a" * 40
LECTURER_WALLET = "0x" + "b" * 40


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
                      "WTF_CSRF_ENABLED": False, "RPC_URL": "", "CONTRACT_ADDRESS": ""})
    with app.app_context():
        admin = User(username="admin", role="admin", wallet_address=ADMIN_WALLET, chain_authorised=True)
        admin.set_password("admin-pass-123")
        lecturer = User(username="lecturer", role="lecturer", wallet_address=LECTURER_WALLET)
        lecturer.set_password("lecturer-pass-123")
        db.session.add_all([admin, lecturer])
        db.session.commit()
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=True)
