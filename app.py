import os
import uuid

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_from_directory, url_for)
from werkzeug.utils import secure_filename

import crypto_engine as engine
from models import AppSetting, FileOperation, User, db

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
STORAGE = os.path.join(BASE_DIR, "storage")
FOLDERS = {"encrypt": os.path.join(STORAGE, "encrypted"),
           "decrypt": os.path.join(STORAGE, "decrypted")}

DEFAULT_MIN_PASSWORD = 8

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", os.urandom(24).hex())
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "app.db")
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024   # 50 MB per upload
db.init_app(app)

for folder in FOLDERS.values():
    os.makedirs(folder, exist_ok=True)


# ---------- helpers ----------

def current_user():
    """Version 1 is a single local user, as allowed in the project brief."""
    user = User.query.filter_by(username="local").first()
    if user is None:
        user = User(username="local")
        db.session.add(user)
        db.session.commit()
    return user


def get_setting(user, name, default):
    row = AppSetting.query.filter_by(user_id=user.id, setting_name=name).first()
    return row.setting_value if row else default


def min_password_length(user):
    try:
        return int(get_setting(user, "min_password_length", DEFAULT_MIN_PASSWORD))
    except ValueError:
        return DEFAULT_MIN_PASSWORD


def output_name(operation, original):
    """encrypt: report.pdf -> report.pdf.enc   decrypt: report.pdf.enc -> report.pdf"""
    if operation == "encrypt":
        return original + ".enc"
    if original.lower().endswith(".enc") and len(original) > 4:
        return original[:-4]
    return original + ".dec"


def log_operation(user, operation, original, status, size=None,
                  output=None, stored=None, error=None):
    """Save metadata about one attempt. Passwords and keys are never saved."""
    row = FileOperation(
        user_id=user.id, operation_type=operation, original_filename=original,
        output_filename=output, stored_filename=stored, file_size=size,
        status=status, error_message=error)
    db.session.add(row)
    db.session.commit()
    return row


def result_for(operation):
    """The finished operation to show a download button for (own files only)."""
    done = request.args.get("done", type=int)
    if not done:
        return None
    op = db.session.get(FileOperation, done)
    user = current_user()
    if (op and op.user_id == user.id and op.operation_type == operation
            and op.status == "success"):
        return op
    return None


def handle(operation):
    page = "encrypt_page" if operation == "encrypt" else "decrypt_page"
    user = current_user()
    upload = request.files.get("file")
    password = request.form.get("password", "")
    confirm = request.form.get("confirm", "")

    if upload is None or upload.filename == "":
        flash("Choose a file first.", "danger")
        return redirect(url_for(page))

    original = secure_filename(upload.filename) or "file"
    data = upload.read()

    # Password validation
    if operation == "encrypt":
        minimum = min_password_length(user)
        if len(password) < minimum:
            flash(f"Use a password with at least {minimum} characters.", "danger")
            return redirect(url_for(page))
        if confirm and confirm != password:
            flash("The two passwords do not match.", "danger")
            return redirect(url_for(page))
    elif not password:
        flash("Enter the password used to encrypt this file.", "danger")
        return redirect(url_for(page))

    try:
        if operation == "encrypt":
            result = engine.encrypt_bytes(data, password)
        else:
            result = engine.decrypt_bytes(data, password)
    except engine.CryptoError as exc:
        flash(str(exc), "danger")
        log_operation(user, operation, original, "failed", len(data), error=str(exc))
        return redirect(url_for(page))

    shown = output_name(operation, original)
    stored = uuid.uuid4().hex[:12] + "_" + shown
    with open(os.path.join(FOLDERS[operation], stored), "wb") as fh:
        fh.write(result)

    row = log_operation(user, operation, original, "success", len(data), shown, stored)
    verb = "Encrypted" if operation == "encrypt" else "Decrypted"
    flash(f"{verb} {original}. Your file is ready to download.", "success")
    return redirect(url_for(page, done=row.id))


# ---------- routes ----------

@app.route("/")
def index():
    """Dashboard: totals, shortcuts and recent activity."""
    user = current_user()
    done = FileOperation.query.filter_by(user_id=user.id, status="success")
    encrypted = done.filter_by(operation_type="encrypt").count()
    decrypted = done.filter_by(operation_type="decrypt").count()
    recent = (FileOperation.query.filter_by(user_id=user.id)
              .order_by(FileOperation.created_at.desc()).limit(5).all())
    return render_template("index.html", recent=recent,
                           encrypted=encrypted, decrypted=decrypted)


@app.get("/encrypt")
def encrypt_page():
    user = current_user()
    return render_template("encrypt.html", result=result_for("encrypt"),
                           min_length=min_password_length(user))


@app.post("/encrypt")
def encrypt_route():
    return handle("encrypt")


@app.get("/decrypt")
def decrypt_page():
    return render_template("decrypt.html", result=result_for("decrypt"))


@app.post("/decrypt")
def decrypt_route():
    return handle("decrypt")


@app.route("/history")
def history():
    user = current_user()
    ops = (FileOperation.query.filter_by(user_id=user.id)
           .order_by(FileOperation.created_at.desc()).all())
    return render_template("history.html", ops=ops)


@app.route("/download/<int:op_id>")
def download(op_id):
    """Only the user who created an output file can download it."""
    user = current_user()
    op = db.session.get(FileOperation, op_id)
    if (op is None or op.user_id != user.id or op.status != "success"
            or not op.stored_filename):
        abort(404)
    folder = FOLDERS[op.operation_type]
    return send_from_directory(folder, op.stored_filename, as_attachment=True,
                               download_name=op.output_filename)


@app.route("/settings", methods=["GET", "POST"])
def settings():
    user = current_user()
    if request.method == "POST":
        raw = request.form.get("min_password_length", "")
        if not raw.isdigit() or not 8 <= int(raw) <= 64:
            flash("Enter a number between 8 and 64.", "danger")
        else:
            row = AppSetting.query.filter_by(
                user_id=user.id, setting_name="min_password_length").first()
            if row is None:
                row = AppSetting(user_id=user.id, setting_name="min_password_length",
                                 setting_value=raw)
                db.session.add(row)
            else:
                row.setting_value = raw
            db.session.commit()
            flash("Settings saved.", "success")
        return redirect(url_for("settings"))
    return render_template("settings.html", min_length=min_password_length(user))


@app.errorhandler(413)
def too_large(_):
    flash("That file is over the 50 MB limit.", "danger")
    return redirect(url_for("index"))


@app.template_filter("filesize")
def filesize(n):
    if n is None:
        return "-"
    for unit in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=False)
