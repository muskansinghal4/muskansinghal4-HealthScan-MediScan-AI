from flask import (
    Blueprint,
    render_template,
    flash,
    redirect,
    url_for,
    make_response,
    request,
)
from models.database import db, Report, Biomarker
from services import rag_service, gemini_service, pdf_service
from routes.auth import login_required
import logging

analyze_bp = Blueprint("analyze", __name__)
logger = logging.getLogger(__name__)


def parse_float(value):
    if value is None or value == "" or value == "N/A":
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


@analyze_bp.route("/analyze/<int:report_id>")
@login_required
def analyze_report(report_id):
    try:
        report = Report.query.get_or_404(report_id)
        patient = report.patient

        if report.analysis_json:
            biomarkers = Biomarker.query.filter_by(report_id=report.id).all()
            return render_template(
                "results.html",
                report=report,
                patient=patient,
                analysis=report.analysis_json,
                biomarkers=biomarkers,
            )

        query_text = report.extracted_text[:500] if report.extracted_text else ""
        rag_context = ""

        try:
            rag_context = rag_service.get_relevant_context(query_text)
        except Exception as e:
            logger.warning(f"RAG context retrieval failed: {e}")

        analysis = gemini_service.analyze_report(report.extracted_text, rag_context)

        report.analysis_json = analysis
        db.session.commit()

        biomarkers_data = analysis.get("biomarkers", [])
        for marker in biomarkers_data:
            biomarker = Biomarker(
                report_id=report.id,
                marker_name=marker.get("name", ""),
                value=parse_float(marker.get("value")),
                unit=marker.get("unit", ""),
                normal_min=parse_float(marker.get("normal_min")),
                normal_max=parse_float(marker.get("normal_max")),
                is_abnormal=marker.get("is_abnormal", False),
            )
            db.session.add(biomarker)
        db.session.commit()

        biomarkers = Biomarker.query.filter_by(report_id=report.id).all()

        return render_template(
            "results.html",
            report=report,
            patient=patient,
            analysis=analysis,
            biomarkers=biomarkers,
        )

    except Exception as e:
        logger.error(f"Analysis error: {e}")
        flash(f"Error analyzing report: {str(e)}", "error")
        return redirect(url_for("dashboard.dashboard"))


@analyze_bp.route("/export-pdf/<int:report_id>", methods=["POST"])
@login_required
def export_pdf(report_id):
    try:
        report = Report.query.get_or_404(report_id)
        patient = report.patient
        analysis = report.analysis_json or {}
        biomarkers = Biomarker.query.filter_by(report_id=report.id).all()

        import json

        data = request.get_json()
        selected_questions = data.get("questions", []) if data else []

        logger.info(
            f"Exporting PDF for report {report_id}, questions: {selected_questions}"
        )

        pdf_bytes = pdf_service.generate_report_pdf(
            patient, report, analysis, biomarkers, selected_questions
        )

        response = make_response(pdf_bytes)
        response.headers["Content-Type"] = "application/pdf"
        filename = f"HealthScan_{patient.name.replace(' ', '_')}_{report.uploaded_at.strftime('%Y%m%d')}.pdf"
        response.headers["Content-Disposition"] = f"attachment; filename={filename}"
        return response

    except Exception as e:
        logger.error(f"PDF export error: {e}")
        import traceback

        logger.error(traceback.format_exc())
        return {"error": str(e)}, 500
