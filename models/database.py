from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    patients = db.relationship("Patient", backref="user", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Patient(db.Model):
    __tablename__ = "patients"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    relation = db.Column(db.String(50), default="Self")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reports = db.relationship("Report", backref="patient", lazy=True)


class Report(db.Model):
    __tablename__ = "reports"
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    file_name = db.Column(db.String(255))
    report_date = db.Column(db.Date, nullable=True)
    extracted_text = db.Column(db.Text)
    analysis_json = db.Column(db.JSON)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    biomarkers = db.relationship("Biomarker", backref="report", lazy=True)


class Biomarker(db.Model):
    __tablename__ = "biomarkers"
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey("reports.id"), nullable=False)
    marker_name = db.Column(db.String(100))
    value = db.Column(db.Float)
    unit = db.Column(db.String(50))
    normal_min = db.Column(db.Float)
    normal_max = db.Column(db.Float)
    is_abnormal = db.Column(db.Boolean, default=False)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)


def init_db(app):
    import pymysql
    import os
    from config import Config

    try:
        conn = pymysql.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
        )
        conn.cursor().execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DB}")
        conn.close()
    except Exception as e:
        print(f"Database connection error: {e}")
        raise

    db.init_app(app)
    with app.app_context():
        db.create_all()
