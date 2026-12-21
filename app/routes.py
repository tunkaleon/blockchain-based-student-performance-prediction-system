"""All pages and API endpoints of the web application."""
import csv
import io
import re
from functools import wraps

from flask import (Blueprint, Response, abort, flash, jsonify, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required, login_user, logout_user

from . import chain, db
from .integrity import build_record, hash_of, new_reference, new_salt, record_hash
from .ml_service import MODEL_VERSION, predict
from .models import AcademicRecord, Student, User, utc_now_iso

bp = Blueprint("main", __name__)

LIMITS = {"attendance": 100, "assignment_marks": 20, "cat_marks": 20, "previous_exam_marks": 60}
LABELS = {"attendance": "Attendance (%)", "assignment_marks": "Assignment marks",
          "cat_marks": "CAT marks", "previous_exam_marks": "Previous exam marks"}
WALLET_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


# ---------------------------------------------------------------- helpers
def role_required(*roles):
    """Allow only logged-in users with one of the given roles."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def parse_marks(form):
    """Validate the four academic values. Returns (values, errors)."""
    values, errors = {}, []
    for field, maximum in LIMITS.items():
        raw = (form.get(field) or "").strip()
        try:
            value = float(raw)
        except ValueError:
            errors.append(f"{LABELS[field]} must be a number.")
            continue
        if not 0 <= value <= maximum:
            errors.append(f"{LABELS[field]} must be between 0 and {maximum}.")
        values[field] = value
    return values, errors


def create_record(student, values, previous=None):
    """Predict, hash and save a new academic prediction record (or a corrected version)."""
    label, fail_probability = predict(values["attendance"], values["assignment_marks"],
                                      values["cat_marks"], values["previous_exam_marks"])
    rec = AcademicRecord(
        record_id=new_reference(), student=student, prediction=label,
        fail_probability=fail_probability, model_version=MODEL_VERSION,
        created_at=utc_now_iso(), salt=new_salt(), created_by=current_user.id,
        version=previous.version + 1 if previous else 1,
        previous_record_id=previous.record_id if previous else None, **values)
    data = build_record(student.student_ref, rec.attendance, rec.assignment_marks, rec.cat_marks,
                        rec.previous_exam_marks, rec.prediction, rec.model_version, rec.created_at)
    rec.record_hash = record_hash(data, rec.salt)
    db.session.add(rec)
    db.session.commit()
    return rec


def explorer_tx(tx_hash):
    from flask import current_app
    return f"{current_app.config['EXPLORER_URL']}/tx/{tx_hash}" if tx_hash else None


# ---------------------------------------------------------------- authentication
@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip()).first()
        if user and user.check_password(request.form.get("password", "")):
            if not user.is_active:
                flash("This account is disabled. Contact the administrator.", "danger")
            else:
                login_user(user)
                return redirect(url_for("main.dashboard"))
        else:
            flash("Wrong username or password.", "danger")
    return render_template("login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.login"))


# ---------------------------------------------------------------- dashboard and report
@bp.route("/")
@login_required
def dashboard():
    students = Student.query.order_by(Student.full_name).all()
    latest = [s.latest_record for s in students if s.latest_record]
    at_risk = sorted([r for r in latest if r.prediction == "Fail"],
                     key=lambda r: r.fail_probability or 0, reverse=True)
    stats = {
        "students": len(students),
        "records": AcademicRecord.query.count(),
        "at_risk": len(at_risk),
        "pass": sum(1 for r in latest if r.prediction == "Pass"),
        "confirmed": AcademicRecord.query.filter_by(tx_status="confirmed").count(),
        "pending": AcademicRecord.query.filter(AcademicRecord.tx_status.in_(["local", "pending"])).count(),
    }
    return render_template("dashboard.html", stats=stats, at_risk=at_risk)


@bp.route("/report.csv")
@login_required
def report():
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Student number", "Full name", "Version", "Attendance", "Assignment", "CAT",
                     "Previous exam", "Prediction", "Fail probability", "Model version",
                     "Created at (UTC)", "Blockchain status", "Transaction hash"])
    for s in Student.query.order_by(Student.student_number).all():
        for r in s.records:
            writer.writerow([s.student_number, s.full_name, r.version, r.attendance,
                             r.assignment_marks, r.cat_marks, r.previous_exam_marks, r.prediction,
                             r.fail_probability, r.model_version, r.created_at, r.tx_status,
                             r.tx_hash or ""])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=prediction_report.csv"})


# ---------------------------------------------------------------- user management (admin)
@bp.route("/admin/users", methods=["GET", "POST"])
@role_required("admin")
def users():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        wallet = request.form.get("wallet_address", "").strip()
        if not username or len(password) < 8:
            flash("Username is required and the password must have at least 8 characters.", "danger")
        elif not WALLET_RE.match(wallet):
            flash("Wallet address must look like 0x followed by 40 hex characters.", "danger")
        elif User.query.filter_by(username=username).first():
            flash("This username already exists.", "danger")
        else:
            user = User(username=username, role="lecturer", wallet_address=wallet)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash(f"Lecturer {username} created. Now authorise the wallet on the blockchain.", "success")
        return redirect(url_for("main.users"))
    return render_template("users.html", users=User.query.order_by(User.role, User.username).all())


@bp.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash("You cannot disable your own account.", "danger")
    else:
        user.active = not user.active
        db.session.commit()
        flash(f"{user.username} is now {'active' if user.active else 'disabled'}.", "info")
    return redirect(url_for("main.users"))


# ---------------------------------------------------------------- students (lecturer)
@bp.route("/students", methods=["GET", "POST"])
@role_required("lecturer", "admin")
def students():
    if request.method == "POST":
        if current_user.role != "lecturer":
            abort(403)
        number = request.form.get("student_number", "").strip().upper()
        name = request.form.get("full_name", "").strip()
        if not re.match(r"^[A-Z0-9]{3,20}$", number) or not name:
            flash("Enter a student number (letters and digits) and a full name.", "danger")
        elif Student.query.filter_by(student_number=number).first():
            flash("This student number already exists.", "danger")
        else:
            student = Student(student_number=number, full_name=name,
                              student_ref=new_reference(), created_by=current_user.id)
            db.session.add(student)
            db.session.commit()
            flash("Student saved. Register the student reference on the blockchain.", "success")
            return redirect(url_for("main.student_detail", student_id=student.id))
        return redirect(url_for("main.students"))
    q = request.args.get("q", "").strip()
    query = Student.query
    if q:
        query = query.filter((Student.full_name.ilike(f"%{q}%")) | (Student.student_number.ilike(f"%{q}%")))
    return render_template("students.html", students=query.order_by(Student.full_name).all(), q=q)


@bp.route("/students/<int:student_id>", methods=["GET", "POST"])
@role_required("lecturer", "admin")
def student_detail(student_id):
    student = db.get_or_404(Student, student_id)
    if request.method == "POST":                      # update name
        if current_user.role != "lecturer":
            abort(403)
        name = request.form.get("full_name", "").strip()
        if name:
            student.full_name = name
            db.session.commit()
            flash("Student updated.", "success")
        return redirect(url_for("main.student_detail", student_id=student.id))
    return render_template("student_detail.html", student=student, labels=LABELS, limits=LIMITS)


@bp.route("/students/<int:student_id>/records", methods=["POST"])
@role_required("lecturer")
def add_record(student_id):
    student = db.get_or_404(Student, student_id)
    values, errors = parse_marks(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
    else:
        rec = create_record(student, values)
        flash(f"Prediction: {rec.prediction} (probability of failing {rec.fail_probability:.0%}). "
              "Saved locally. Now register it on the blockchain.", "success")
    return redirect(url_for("main.student_detail", student_id=student.id))


@bp.route("/records/<int:rec_id>")
@role_required("lecturer", "admin")
def record_detail(rec_id):
    rec = db.get_or_404(AcademicRecord, rec_id)
    return render_template("record_detail.html", rec=rec, labels=LABELS, limits=LIMITS,
                           explorer=explorer_tx(rec.tx_hash), result=None)


@bp.route("/records/<int:rec_id>/correct", methods=["POST"])
@role_required("lecturer")
def correct_record(rec_id):
    previous = db.get_or_404(AcademicRecord, rec_id)
    if previous.tx_status != "confirmed":
        flash("Only a record confirmed on the blockchain can be corrected with a new version.", "danger")
        return redirect(url_for("main.record_detail", rec_id=rec_id))
    values, errors = parse_marks(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("main.record_detail", rec_id=rec_id))
    rec = create_record(previous.student, values, previous=previous)
    flash(f"Correction saved as version {rec.version}. Register it on the blockchain.", "success")
    return redirect(url_for("main.record_detail", rec_id=rec.id))


@bp.route("/records/<int:rec_id>/verify", methods=["POST"])
@role_required("admin", "lecturer")
def verify_record(rec_id):
    """Recompute the hash from the database and compare it with the hash on the blockchain."""
    rec = db.get_or_404(AcademicRecord, rec_id)
    recomputed = hash_of(rec)
    result = {"recomputed": recomputed, "onchain": None, "ok": False}
    if rec.tx_status != "confirmed":
        result["message"] = "This record is not confirmed on the blockchain yet, so it cannot be verified."
    else:
        try:
            onchain = chain.onchain_record(rec.record_id)
        except Exception as exc:               # network or configuration problem
            onchain, result["message"] = None, f"Could not reach the blockchain: {exc}"
        if onchain:
            result["onchain"] = onchain["record_hash"]
            result["ok"] = recomputed == onchain["record_hash"]
            result["message"] = ("Verification successful: the record matches the hash registered on the blockchain."
                                 if result["ok"] else
                                 "Verification FAILED: the record was modified after it was registered.")
        elif "message" not in result:
            result["message"] = "Record not found on the blockchain."
    return render_template("record_detail.html", rec=rec, labels=LABELS, limits=LIMITS,
                           explorer=explorer_tx(rec.tx_hash), result=result)


# ---------------------------------------------------------------- blockchain API (used by static/js/chain.js)
def _target(kind, obj_id):
    model = {"student": Student, "record": AcademicRecord, "user": User}.get(kind)
    if model is None:
        abort(404)
    obj = db.get_or_404(model, obj_id)
    if kind == "user" and current_user.role != "admin":
        abort(403)
    if kind in ("student", "record") and current_user.role != "lecturer":
        abort(403)
    return obj


@bp.route("/api/<kind>/<int:obj_id>/chain-data")
@login_required
def chain_data(kind, obj_id):
    obj = _target(kind, obj_id)
    if kind == "student":
        return jsonify(method="registerStudent", args=["0x" + obj.student_ref])
    if kind == "record":
        if obj.student.ref_tx_status != "confirmed":
            return jsonify(error="Register the student on the blockchain first."), 409
        if obj.previous_record_id:
            return jsonify(method="registerCorrection",
                           args=["0x" + obj.record_id, "0x" + obj.previous_record_id, "0x" + obj.record_hash])
        return jsonify(method="registerRecord",
                       args=["0x" + obj.record_id, "0x" + obj.student.student_ref, "0x" + obj.record_hash])
    action = request.args.get("action", "authorise")
    if action not in ("authorise", "revoke") or not obj.wallet_address:
        return jsonify(error="Invalid action or missing wallet address."), 400
    method = "authoriseLecturer" if action == "authorise" else "revokeLecturer"
    return jsonify(method=method, args=[obj.wallet_address], action=action)


@bp.route("/api/<kind>/<int:obj_id>/tx", methods=["POST"])
@login_required
def save_tx(kind, obj_id):
    obj = _target(kind, obj_id)
    data = request.get_json(silent=True) or {}
    tx_hash = str(data.get("tx_hash", ""))
    if not re.match(r"^0x[0-9a-fA-F]{64}$", tx_hash):
        return jsonify(error="Invalid transaction hash."), 400
    if kind == "student":
        obj.ref_tx_hash, obj.ref_tx_status = tx_hash, "pending"
    elif kind == "record":
        obj.tx_hash, obj.tx_status = tx_hash, "pending"
    else:
        obj.auth_tx_hash, obj.auth_tx_status = tx_hash, "pending"
        obj.pending_action = data.get("action", "authorise")
    db.session.commit()
    return jsonify(status="pending")


@bp.route("/api/<kind>/<int:obj_id>/tx-status")
@login_required
def tx_status(kind, obj_id):
    model = {"student": Student, "record": AcademicRecord, "user": User}.get(kind) or abort(404)
    obj = db.get_or_404(model, obj_id)
    field = {"student": ("ref_tx_hash", "ref_tx_status"), "record": ("tx_hash", "tx_status"),
             "user": ("auth_tx_hash", "auth_tx_status")}[kind]
    tx_hash, status = getattr(obj, field[0]), getattr(obj, field[1])
    if status == "pending" and tx_hash:
        try:
            status = chain.tx_status(tx_hash)
        except Exception as exc:
            return jsonify(status="pending", error=str(exc))
        setattr(obj, field[1], status)
        if kind == "user" and status == "confirmed":
            obj.chain_authorised = obj.pending_action == "authorise"
        db.session.commit()
    return jsonify(status=status, tx_hash=tx_hash, explorer=explorer_tx(tx_hash))
