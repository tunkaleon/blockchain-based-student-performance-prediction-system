"""Deterministic record formatting, salted hashing and random references."""
import hashlib
import json
import secrets


def new_reference():
    """Random 32-byte value as 64 hex characters (student references and record IDs)."""
    return secrets.token_hex(32)


def new_salt():
    return secrets.token_hex(16)


def build_record(student_ref, attendance, assignment, cat, previous_exam,
                 prediction, model_version, timestamp):
    """Every number is formatted the same way, so the text (and hash) never changes by accident."""
    return {
        "student_ref": student_ref,
        "attendance": f"{float(attendance):.1f}",
        "assignment": f"{float(assignment):.1f}",
        "cat": f"{float(cat):.1f}",
        "previous_exam": f"{float(previous_exam):.1f}",
        "prediction": prediction,
        "model_version": model_version,
        "timestamp": timestamp,
    }


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":"))


def record_hash(record, salt):
    """SHA-256 of salt + canonical record, as 64 hex characters (fits Solidity bytes32)."""
    return hashlib.sha256((salt + canonical(record)).encode("utf-8")).hexdigest()


def hash_of(rec):
    """Recompute the hash of an AcademicRecord row from the values stored in the database."""
    data = build_record(rec.student.student_ref, rec.attendance, rec.assignment_marks,
                        rec.cat_marks, rec.previous_exam_marks, rec.prediction,
                        rec.model_version, rec.created_at)
    return record_hash(data, rec.salt)
