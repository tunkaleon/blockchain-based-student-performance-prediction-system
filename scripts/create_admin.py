"""Create the first administrator account.
Usage: python scripts/create_admin.py <username> <password> <admin_wallet_address>
The wallet must be the MetaMask account that deployed the smart contract."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app, db               # noqa: E402
from app.models import User                  # noqa: E402

if len(sys.argv) != 4:
    sys.exit(__doc__)
username, password, wallet = sys.argv[1:]
app = create_app()
with app.app_context():
    if User.query.filter_by(username=username).first():
        sys.exit("This username already exists.")
    admin = User(username=username, role="admin", wallet_address=wallet, chain_authorised=True)
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    print(f"Administrator {username} created.")
