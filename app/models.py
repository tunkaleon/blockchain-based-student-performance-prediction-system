"""Database tables (off-chain storage)."""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from . import db


def utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)            # "admin" or "lecturer"
    wallet_address = db.Column(db.String(42))                  # MetaMask address
    active = db.Column(db.Boolean, nullable=False, default=True)
    # Blockchain authorisation of the lecturer's wallet
    chain_authorised = db.Column(db.Boolean, nullable=False, default=False)
    pending_action = db.Column(db.String(20))                  # "authorise" or "revoke"
    auth_tx_hash = db.Column(db.String(66))
    auth_tx_status = db.Column(db.String(20), nullable=False, default="none")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self):                # used by Flask-Login: disabled users cannot log in
        return bool(self.active)


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_number = db.Column(db.String(20), unique=True, nullable=False)   # off-chain only
    full_name = db.Column(db.String(120), nullable=False)                    # off-chain only
    student_ref = db.Column(db.String(64), unique=True, nullable=False)      # random, also on-chain
    ref_tx_hash = db.Column(db.String(66))
    ref_tx_status = db.Column(db.String(20), nullable=False, default="local")
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    created_at = db.Column(db.String(20), nullable=False, default=utc_now_iso)
    records = db.relationship("AcademicRecord", backref="student",
                              order_by="AcademicRecord.id", lazy=True)

    @property
    def latest_record(self):
        return self.records[-1] if self.records else None


class AcademicRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.String(64), unique=True, nullable=False)        # random, also on-chain
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    attendance = db.Column(db.Float, nullable=False)
    assignment_marks = db.Column(db.Float, nullable=False)
    cat_marks = db.Column(db.Float, nullable=False)
    previous_exam_marks = db.Column(db.Float, nullable=False)
    prediction = db.Column(db.String(4), nullable=False)                     # "Pass" or "Fail"
    fail_probability = db.Column(db.Float)
    model_version = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.String(20), nullable=False)                    # used in the hash
    salt = db.Column(db.String(32), nullable=False)
    record_hash = db.Column(db.String(64), nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)
    previous_record_id = db.Column(db.String(64))                            # set for corrections
    tx_hash = db.Column(db.String(66))
    tx_status = db.Column(db.String(20), nullable=False, default="local")    # local/pending/confirmed/failed
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"))
