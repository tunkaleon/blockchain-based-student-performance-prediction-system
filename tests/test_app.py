"""Functional and security tests of the web application (blockchain calls are simulated)."""
from app import chain, db
from app.models import AcademicRecord, Student
from conftest import login

MARKS = {"attendance": "45", "assignment_marks": "8", "cat_marks": "7", "previous_exam_marks": "21"}


def make_student(client):
    client.post("/students", data={"student_number": "STU0001", "full_name": "Test Student"})
    return Student.query.filter_by(student_number="STU0001").first()


def test_login_required(client):
    assert client.get("/").status_code == 302                       # redirected to login


def test_wrong_password_is_rejected(client):
    assert b"Wrong username or password" in login(client, "admin", "bad").data


def test_lecturer_cannot_open_user_management(client):
    login(client, "lecturer", "lecturer-pass-123")
    assert client.get("/admin/users").status_code == 403


def test_admin_cannot_enter_marks(client, app):
    login(client, "lecturer", "lecturer-pass-123")
    with app.app_context():
        sid = make_student(client).id
    client.get("/logout")
    login(client, "admin", "admin-pass-123")
    assert client.post(f"/students/{sid}/records", data=MARKS).status_code == 403


def test_prediction_is_saved_with_hash(client, app):
    login(client, "lecturer", "lecturer-pass-123")
    with app.app_context():
        sid = make_student(client).id
        client.post(f"/students/{sid}/records", data=MARKS)
        rec = AcademicRecord.query.one()
        assert rec.prediction == "Fail"                              # weak marks -> at risk
        assert len(rec.record_hash) == 64 and rec.tx_status == "local"


def test_invalid_marks_are_rejected(client, app):
    login(client, "lecturer", "lecturer-pass-123")
    with app.app_context():
        sid = make_student(client).id
        r = client.post(f"/students/{sid}/records", data=dict(MARKS, attendance="120"), follow_redirects=True)
        assert b"between 0 and 100" in r.data and AcademicRecord.query.count() == 0


def test_record_needs_confirmed_student_before_chain(client, app):
    login(client, "lecturer", "lecturer-pass-123")
    with app.app_context():
        sid = make_student(client).id
        client.post(f"/students/{sid}/records", data=MARKS)
        rid = AcademicRecord.query.one().id
        assert client.get(f"/api/record/{rid}/chain-data").status_code == 409


def test_verification_detects_tampering(client, app, monkeypatch):
    login(client, "lecturer", "lecturer-pass-123")
    with app.app_context():
        student = make_student(client)
        client.post(f"/students/{student.id}/records", data=MARKS)
        rec = AcademicRecord.query.one()
        registered = rec.record_hash                                 # what the chain would hold
        rec.tx_status = "confirmed"
        db.session.commit()
        monkeypatch.setattr(chain, "onchain_record", lambda rid: {"record_hash": registered})

        ok = client.post(f"/records/{rec.id}/verify")
        assert b"Verification successful" in ok.data

        rec.attendance = 95.0                                        # attacker edits the database
        db.session.commit()
        bad = client.post(f"/records/{rec.id}/verify")
        assert b"Verification FAILED" in bad.data


def test_correction_creates_new_version(client, app):
    login(client, "lecturer", "lecturer-pass-123")
    with app.app_context():
        student = make_student(client)
        client.post(f"/students/{student.id}/records", data=MARKS)
        first = AcademicRecord.query.one()
        first.tx_status = "confirmed"
        db.session.commit()
        client.post(f"/records/{first.id}/correct", data=dict(MARKS, assignment_marks="9"))
        second = AcademicRecord.query.order_by(AcademicRecord.id.desc()).first()
        assert second.version == 2 and second.previous_record_id == first.record_id
        assert first.record_hash != second.record_hash               # the original is untouched


def test_report_export(client, app):
    login(client, "lecturer", "lecturer-pass-123")
    with app.app_context():
        sid = make_student(client).id
        client.post(f"/students/{sid}/records", data=MARKS)
    r = client.get("/report.csv")
    assert r.mimetype == "text/csv" and b"STU0001" in r.data
