"""Set a new password for an existing account (for example if you forgot the admin password).
Usage: python scripts/reset_password.py <username> <new_password>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app, db               # noqa: E402
from app.models import User                  # noqa: E402

if len(sys.argv) != 3:
    sys.exit(__doc__)
username, password = sys.argv[1:]
app = create_app()
with app.app_context():
    user = User.query.filter_by(username=username).first()
    if not user:
        names = ", ".join(u.username for u in User.query.all()) or "none"
        sys.exit(f"No account called '{username}'. Accounts in the database: {names}")
    user.set_password(password)
    user.active = True
    db.session.commit()
    print(f"Password for {username} ({user.role}) changed. You can log in now.")
