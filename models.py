from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    operations = db.relationship("FileOperation", backref="user", lazy=True)
    settings = db.relationship("AppSetting", backref="user", lazy=True)


class FileOperation(db.Model):
    """One row per encrypt/decrypt attempt. Never stores passwords or keys."""
    __tablename__ = "file_operations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    operation_type = db.Column(db.String(10), nullable=False)    # encrypt / decrypt
    original_filename = db.Column(db.String(255), nullable=False)
    output_filename = db.Column(db.String(255))                   # name shown to the user
    stored_filename = db.Column(db.String(300))                   # name on disk (unique)
    file_size = db.Column(db.Integer)                             # input size in bytes
    status = db.Column(db.String(10), nullable=False)             # success / failed
    error_message = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class AppSetting(db.Model):
    __tablename__ = "application_settings"
    __table_args__ = (db.UniqueConstraint("user_id", "setting_name"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    setting_name = db.Column(db.String(100), nullable=False)
    setting_value = db.Column(db.String(255), nullable=False)
