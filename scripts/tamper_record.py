"""DEMO ONLY: change one value of a record directly in the database, as an attacker would,
to show that blockchain verification detects it.
Usage: python scripts/tamper_record.py <record_db_id> <field> <new_value>
Fields: attendance, assignment_marks, cat_marks, previous_exam_marks, prediction"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app, db               # noqa: E402
from app.models import AcademicRecord        # noqa: E402

ALLOWED = {"attendance", "assignment_marks", "cat_marks", "previous_exam_marks", "prediction"}
if len(sys.argv) != 4 or sys.argv[2] not in ALLOWED:
    sys.exit(__doc__)
rec_id, field, value = int(sys.argv[1]), sys.argv[2], sys.argv[3]
app = create_app()
with app.app_context():
    rec = db.get_or_404(AcademicRecord, rec_id)
    old = getattr(rec, field)
    setattr(rec, field, value if field == "prediction" else float(value))
    db.session.commit()
    print(f"Record {rec_id}: {field} changed from {old} to {value}. Now click 'Verify integrity'.")
