from flask import Blueprint, render_template, jsonify, request, session
from models.database import db, Report, Patient, Biomarker
from datetime import datetime
from sqlalchemy import func
from routes.auth import login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    search_query = request.args.get("search", "").strip()
    user_id = session.get("user_id")

    from sqlalchemy import desc, case

    query = (
        Report.query.join(Patient)
        .filter(Patient.user_id == user_id)
        .order_by(
            desc(
                case(
                    (Report.report_date.isnot(None), Report.report_date),
                    else_=Report.uploaded_at,
                )
            )
        )
    )

    if search_query:
        query = query.filter(Patient.name.ilike(f"%{search_query}%"))

    reports = query.all()

    reports_data = []
    for report in reports:
        analysis = report.analysis_json or {}
        risk_score = analysis.get("risk_score", 0)
        try:
            risk_score = int(risk_score)
        except (ValueError, TypeError):
            risk_score = 0
        flags = analysis.get("flags", [])

        display_date = (
            report.report_date.strftime("%Y-%m-%d")
            if report.report_date
            else report.uploaded_at.strftime("%Y-%m-%d")
        )

        reports_data.append(
            {
                "id": report.id,
                "patient_name": report.patient.name,
                "patient_age": report.patient.age,
                "patient_gender": report.patient.gender,
                "patient_relation": report.patient.relation,
                "file_name": report.file_name,
                "display_date": display_date,
                "report_date": report.report_date,
                "uploaded_at": report.uploaded_at.strftime("%Y-%m-%d %H:%M"),
                "risk_score": risk_score,
                "flag_count": len(flags),
            }
        )

    patients = Patient.query.filter_by(user_id=user_id).all()

    user_name = session.get("user_name", "User")
    stats = get_stats(user_id)

    return render_template(
        "dashboard.html",
        reports=reports_data,
        patients=patients,
        stats=stats,
        user_name=user_name,
    )


def get_stats(user_id=None):
    if user_id:
        reports = Report.query.join(Patient).filter(Patient.user_id == user_id).all()
        self_patients = (
            db.session.query(Patient)
            .filter(Patient.user_id == user_id, Patient.relation == "Self")
            .all()
        )
        unique_self_names = set(p.name.lower() for p in self_patients)
    else:
        reports = Report.query.all()
        self_patients = Patient.query.filter_by(relation="Self").all()
        unique_self_names = set(p.name.lower() for p in self_patients)

    total_reports = len(reports)
    total_patients = len(unique_self_names)

    risk_scores = []
    for report in reports:
        analysis = report.analysis_json or {}
        rs = analysis.get("risk_score", 0)
        if rs:
            try:
                risk_scores.append(int(rs))
            except (ValueError, TypeError):
                pass

    avg_risk = round(sum(risk_scores) / len(risk_scores), 1) if risk_scores else 0
    high_risk_count = len([r for r in risk_scores if r >= 60])
    low_risk_count = len([r for r in risk_scores if r < 30])

    return {
        "total_reports": total_reports,
        "total_patients": total_patients,
        "avg_risk": avg_risk,
        "high_risk_count": high_risk_count,
        "low_risk_count": low_risk_count,
    }


@dashboard_bp.route("/api/stats")
@login_required
def get_stats_api():
    user_id = session.get("user_id")
    return jsonify(get_stats(user_id))


@dashboard_bp.route("/api/risk-distribution")
@login_required
def get_risk_distribution():
    user_id = session.get("user_id")
    reports = Report.query.join(Patient).filter(Patient.user_id == user_id).all()

    low = 0
    medium = 0
    high = 0

    for report in reports:
        analysis = report.analysis_json or {}
        rs = analysis.get("risk_score", 0)
        try:
            rs = int(rs)
            if rs < 30:
                low += 1
            elif rs < 60:
                medium += 1
            else:
                high += 1
        except (ValueError, TypeError):
            pass

    return jsonify(
        {
            "labels": ["Low Risk (<30)", "Medium Risk (30-59)", "High Risk (≥60)"],
            "data": [low, medium, high],
        }
    )


@dashboard_bp.route("/api/abnormal-biomarkers")
@login_required
def get_abnormal_biomarkers():
    user_id = session.get("user_id")
    abnormal = (
        Biomarker.query.join(Report)
        .join(Patient)
        .filter(Patient.user_id == user_id, Biomarker.is_abnormal == True)
        .all()
    )

    marker_counts = {}
    for bm in abnormal:
        name = bm.marker_name
        if name in marker_counts:
            marker_counts[name] += 1
        else:
            marker_counts[name] = 1

    sorted_markers = sorted(marker_counts.items(), key=lambda x: x[1], reverse=True)[
        :10
    ]

    return jsonify(
        {
            "labels": [m[0] for m in sorted_markers],
            "data": [m[1] for m in sorted_markers],
        }
    )


@dashboard_bp.route("/api/reports-timeline")
@login_required
def get_reports_timeline():
    from sqlalchemy import case

    user_id = session.get("user_id")

    reports = (
        Report.query.join(Patient)
        .filter(Patient.user_id == user_id)
        .order_by(
            case(
                (Report.report_date.isnot(None), Report.report_date),
                else_=Report.uploaded_at,
            )
        )
    ).all()

    timeline = {}
    for report in reports:
        date_to_use = report.report_date if report.report_date else report.uploaded_at
        month_key = date_to_use.strftime("%Y-%m")
        if month_key in timeline:
            timeline[month_key] += 1
        else:
            timeline[month_key] = 1

    return jsonify({"labels": list(timeline.keys()), "data": list(timeline.values())})


@dashboard_bp.route("/api/trends/<int:patient_id>")
@login_required
def get_trends(patient_id):
    from sqlalchemy import case

    patient = Patient.query.get_or_404(patient_id)
    reports = (
        Report.query.filter_by(patient_id=patient_id)
        .order_by(
            case(
                (Report.report_date.isnot(None), Report.report_date),
                else_=Report.uploaded_at,
            )
        )
        .limit(10)
        .all()
    )

    trend_markers = ["Glucose", "HbA1c", "Cholesterol", "Hemoglobin", "TSH"]

    trends = {}
    for marker_name in trend_markers:
        biomarkers = (
            Biomarker.query.filter(Biomarker.report_id.in_([r.id for r in reports]))
            .filter(Biomarker.marker_name.ilike(f"%{marker_name}%"))
            .all()
        )

        if biomarkers:
            marker_reports = {b.report_id: b for b in biomarkers}
            dates = []
            values = []
            for report in reports:
                if report.id in marker_reports:
                    bm = marker_reports[report.id]
                    date_to_use = (
                        report.report_date if report.report_date else report.uploaded_at
                    )
                    dates.append(date_to_use.strftime("%Y-%m-%d"))
                    values.append(bm.value)

            if dates:
                trends[marker_name] = {
                    "dates": dates,
                    "values": values,
                    "normal_min": biomarkers[0].normal_min,
                    "normal_max": biomarkers[0].normal_max,
                }

    return jsonify(trends)


@dashboard_bp.route("/api/compare/<int:patient_id>")
@login_required
def compare_reports(patient_id):
    from sqlalchemy import case

    patient = Patient.query.get_or_404(patient_id)
    reports = (
        Report.query.filter_by(patient_id=patient_id)
        .order_by(
            case(
                (Report.report_date.isnot(None), Report.report_date),
                else_=Report.uploaded_at,
            )
        )
        .all()
    )

    if len(reports) < 2:
        return jsonify({"error": "Need at least 2 reports to compare"})

    latest_report = reports[-1]
    previous_report = reports[-2]

    latest_date = (
        latest_report.report_date
        if latest_report.report_date
        else latest_report.uploaded_at
    )
    previous_date = (
        previous_report.report_date
        if previous_report.report_date
        else previous_report.uploaded_at
    )

    latest_biomarkers = {b.marker_name: b for b in latest_report.biomarkers}
    previous_biomarkers = {b.marker_name: b for b in previous_report.biomarkers}

    improved = []
    worsened = []
    unchanged = []

    for marker_name, latest_bm in latest_biomarkers.items():
        if marker_name in previous_biomarkers:
            prev_bm = previous_biomarkers[marker_name]
            if latest_bm.value is not None and prev_bm.value is not None:
                change = latest_bm.value - prev_bm.value

                is_high_bad = marker_name.lower() in [
                    "glucose",
                    "hba1c",
                    "cholesterol",
                    "triglycerides",
                    "ldl",
                    "creatinine",
                    "uric acid",
                ]

                if abs(change) < 0.01:
                    unchanged.append(
                        {
                            "marker": marker_name,
                            "latest": latest_bm.value,
                            "previous": prev_bm.value,
                            "unit": latest_bm.unit or "",
                        }
                    )
                elif is_high_bad:
                    if change < 0:
                        improved.append(
                            {
                                "marker": marker_name,
                                "latest": latest_bm.value,
                                "previous": prev_bm.value,
                                "change": round(change, 2),
                                "unit": latest_bm.unit or "",
                            }
                        )
                    else:
                        worsened.append(
                            {
                                "marker": marker_name,
                                "latest": latest_bm.value,
                                "previous": prev_bm.value,
                                "change": round(change, 2),
                                "unit": latest_bm.unit or "",
                            }
                        )
                else:
                    if change > 0:
                        improved.append(
                            {
                                "marker": marker_name,
                                "latest": latest_bm.value,
                                "previous": prev_bm.value,
                                "change": round(change, 2),
                                "unit": latest_bm.unit or "",
                            }
                        )
                    else:
                        worsened.append(
                            {
                                "marker": marker_name,
                                "latest": latest_bm.value,
                                "previous": prev_bm.value,
                                "change": round(change, 2),
                                "unit": latest_bm.unit or "",
                            }
                        )

    return jsonify(
        {
            "improved": improved[:5],
            "worsened": worsened[:5],
            "unchanged": unchanged[:5],
            "latest_date": latest_date.strftime("%Y-%m-%d"),
            "previous_date": previous_date.strftime("%Y-%m-%d"),
        }
    )


@dashboard_bp.route("/api/delete-report/<int:report_id>", methods=["DELETE"])
@login_required
def delete_report(report_id):
    user_id = session.get("user_id")
    report = (
        Report.query.join(Patient)
        .filter(Report.id == report_id, Patient.user_id == user_id)
        .first()
    )

    if not report:
        return jsonify({"error": "Report not found"}), 404

    try:
        Biomarker.query.filter_by(report_id=report.id).delete()
        db.session.delete(report)
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
