import os
import uuid
import re
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from models.database import db, Patient, Report
from services import ocr_service, rag_service
from config import Config
from config import Config

upload_bp = Blueprint("upload", __name__)


def extract_date_from_text(text):
    if not text:
        return None
    text = text.upper()

    patterns = [
        r"(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})",
        r"(\d{1,2})[/\-](\d{1,2})[/\-](\d{2})",
        r"DATE[:\s]*(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})",
        r"REPORT DATE[:\s]*(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})",
        r"(\d{1,2})\s+(JAN|FAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d{4})",
        r"(JAN|FAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d{1,2}),?\s+(\d{4})",
    ]

    month_map = {
        "JAN": 1,
        "FEB": 2,
        "MAR": 3,
        "APR": 4,
        "MAY": 5,
        "JUN": 6,
        "JUL": 7,
        "AUG": 8,
        "SEP": 9,
        "OCT": 10,
        "NOV": 11,
        "DEC": 12,
    }

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                if len(match.groups()) == 3:
                    g = match.groups()
                    if g[1].isdigit():
                        if len(g[2]) == 4:
                            day, month, year = int(g[0]), int(g[1]), int(g[2])
                        else:
                            day, month, year = int(g[0]), int(g[1]), 2000 + int(g[2])
                    elif g[1].upper() in month_map:
                        day = int(g[0])
                        month = month_map[g[1].upper()]
                        year = int(g[2])
                    else:
                        continue

                    if 1 <= day <= 31 and 1 <= month <= 12 and 1990 <= year <= 2030:
                        return datetime(year, month, day).date()
            except:
                continue
    return None


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def allowed_mime_type(mime_type):
    return mime_type in Config.ALLOWED_MIME_TYPES.values()


@upload_bp.route("/", methods=["GET", "POST"])
def index():
    if "user_id" not in session:
        if request.method == "POST":
            flash("Please log in to upload", "error")
            return redirect(url_for("auth.login"))
        return render_template("landing.html")

    if request.method == "POST":
        try:
            patient_name = request.form.get("patient_name", "").strip()
            age = request.form.get("age", type=int)
            gender = request.form.get("gender", "").strip()
            relation = request.form.get("relation", "Self").strip()

            if not patient_name:
                flash("Patient name is required", "error")
                return redirect(url_for("upload.index"))

            if "file" not in request.files:
                flash("No file uploaded", "error")
                return redirect(url_for("upload.index"))

            file = request.files["file"]
            if file.filename == "":
                flash("No file selected", "error")
                return redirect(url_for("upload.index"))

            if not allowed_file(file.filename):
                flash("Invalid file type. Allowed: PDF, PNG, JPG, JPEG", "error")
                return redirect(url_for("upload.index"))

            file_ext = file.filename.rsplit(".", 1)[1].lower()
            mime_type = file.content_type
            if not allowed_mime_type(mime_type):
                flash("Invalid file type", "error")
                return redirect(url_for("upload.index"))

            os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
            unique_filename = f"{uuid.uuid4()}.{file_ext}"
            file_path = os.path.join(Config.UPLOAD_FOLDER, unique_filename)
            file.save(file_path)

            user_id = session.get("user_id")

            if relation == "Self":
                existing_patient = Patient.query.filter_by(
                    user_id=user_id, relation="Self"
                ).first()
                if existing_patient:
                    patient = existing_patient
                    patient.age = age
                    patient.gender = gender
                else:
                    patient = Patient(
                        user_id=user_id,
                        name=patient_name,
                        age=age,
                        gender=gender,
                        relation=relation,
                    )
                    db.session.add(patient)
                    db.session.flush()
            else:
                patient = Patient(
                    user_id=user_id,
                    name=patient_name,
                    age=age,
                    gender=gender,
                    relation=relation,
                )
                db.session.add(patient)
                db.session.flush()

            extracted_text = ocr_service.extract_text(file_path)

            report_date = extract_date_from_text(extracted_text)

            report = Report(
                patient_id=patient.id,
                file_name=file.filename,
                report_date=report_date,
                extracted_text=extracted_text,
            )
            db.session.add(report)
            db.session.commit()

            try:
                rag_service.add_report_to_memory(report.id, extracted_text)
            except Exception as e:
                print(f"RAG memory error (non-fatal): {e}")

            return redirect(url_for("analyze.analyze_report", report_id=report.id))

        except Exception as e:
            flash(f"Error processing upload: {str(e)}", "error")
            return redirect(url_for("upload.index"))

    return render_template("index.html")
