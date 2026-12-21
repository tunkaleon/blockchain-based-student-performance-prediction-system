"""Unit tests for hashing: the same record always gives the same hash; any change gives another."""
from app.integrity import build_record, new_reference, record_hash

RECORD = build_record("ab" * 32, 90, 17, 16, 48, "Pass", "v1", "2026-12-08T10:00:00Z")
SALT = "00112233445566778899aabbccddeeff"


def test_hash_is_deterministic():
    assert record_hash(RECORD, SALT) == record_hash(dict(RECORD), SALT)


def test_number_format_does_not_change_hash():
    same = build_record("ab" * 32, 90.0, 17.0, "16", 48, "Pass", "v1", "2026-12-08T10:00:00Z")
    assert record_hash(same, SALT) == record_hash(RECORD, SALT)


def test_any_change_changes_hash():
    for field, value in [("attendance", "91.0"), ("prediction", "Fail"), ("cat", "15.0")]:
        assert record_hash(dict(RECORD, **{field: value}), SALT) != record_hash(RECORD, SALT)


def test_salt_changes_hash():
    assert record_hash(RECORD, SALT) != record_hash(RECORD, "ff" * 16)


def test_hash_fits_bytes32_and_references_are_random():
    assert len(record_hash(RECORD, SALT)) == 64
    assert new_reference() != new_reference() and len(new_reference()) == 64
