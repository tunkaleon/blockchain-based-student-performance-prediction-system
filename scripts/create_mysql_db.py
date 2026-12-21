"""Create the MySQL database for the app (run once, with MySQL started in the XAMPP Control Panel).
Usage: python scripts/create_mysql_db.py
It reads DATABASE_URL from .env, creates the database if it does not exist, then creates the tables."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import os                                    # noqa: E402
import pymysql                               # noqa: E402
from dotenv import load_dotenv               # noqa: E402
from sqlalchemy.engine import make_url       # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
url = make_url(os.getenv("DATABASE_URL", ""))
if not url.drivername.startswith("mysql"):
    sys.exit("DATABASE_URL in .env is not a MySQL address (mysql+pymysql://...).")

try:
    conn = pymysql.connect(host=url.host or "localhost", port=url.port or 3307,
                           user=url.username or "root", password=url.password or "")
except pymysql.err.OperationalError as err:
    sys.exit(f"Cannot connect to MySQL: {err}\nIs MySQL started in the XAMPP Control Panel?")
with conn.cursor() as cur:
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{url.database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
conn.close()
print(f"Database '{url.database}' is ready.")

from app import create_app                   # noqa: E402  (creates the tables)
create_app()
print("Tables user, student and academic_record are ready. Next: python scripts/create_admin.py ...")
