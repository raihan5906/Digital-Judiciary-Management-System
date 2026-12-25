import csv
import io
from flask import Blueprint, render_template, request, session, Response, make_response
from ..auth_utils import login_required, no_cache_response
from ..db import query_db

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")

@reports_bp.route("/")
@login_required
def index():
    # 1. Cases by status
    status_summary = query_db("""
        SELECT current_status, COUNT(*) as count
        FROM `Case`
        GROUP BY current_status
    """)

    # 2. Cases by type
    type_summary = query_db("""
        SELECT case_type, COUNT(*) as count
        FROM `Case`
        GROUP BY case_type
    """)

    # 3. Workload by Judge
    judge_workload = query_db("""
        SELECT u.full_name as judge_name, ct.court_name, j.specialization,
               COUNT(c.case_id) as total_cases,
               SUM(CASE WHEN c.current_status IN ('REGISTERED', 'UNDER_HEARING') THEN 1 ELSE 0 END) as active_cases,
               SUM(CASE WHEN c.current_status = 'RESERVED_FOR_JUDGMENT' THEN 1 ELSE 0 END) as reserved_cases
        FROM Judge j
        JOIN System_User u ON j.user_id = u.user_id
        JOIN Court ct ON j.court_id = ct.court_id
        LEFT JOIN `Case` c ON j.judge_id = c.judge_id
        GROUP BY j.judge_id, u.full_name, ct.court_name, j.specialization
    """)

    # 4. Hearings breakdown
    hearings_summary = query_db("""
        SELECT hearing_status, COUNT(*) as count
        FROM Hearing
        GROUP BY hearing_status
    """)

    resp = make_response(render_template("reports/index.html",
                                         status_summary=status_summary,
                                         type_summary=type_summary,
                                         judge_workload=judge_workload,
                                         hearings_summary=hearings_summary))
    return no_cache_response(resp)

@reports_bp.route("/export-csv")
@login_required
def export_csv():
    report_type = request.args.get("type", "cases")
    si = io.StringIO()
    cw = csv.writer(si)

    if report_type == "cases":
        cw.writerow(["Case ID", "Case Number", "Type", "Title", "Status", "Priority", "Filing Date", "Court"])
        cases = query_db("""
            SELECT c.case_id, c.case_number, c.case_type, c.title, c.current_status, c.priority, c.filing_date, ct.court_name
            FROM `Case` c
            JOIN Court ct ON c.court_id = ct.court_id
            ORDER BY c.case_id ASC
        """)
        for c in cases:
            cw.writerow([c["case_id"], c["case_number"], c["case_type"], c["title"], c["current_status"], c["priority"], c["filing_date"], c["court_name"]])
        filename = "judiciary_cases_report.csv"
    else:
        cw.writerow(["Hearing ID", "Case Number", "Court Room", "Hearing Type", "Date", "Status", "Outcome"])
        hearings = query_db("""
            SELECT h.hearing_id, c.case_number, h.court_room, h.hearing_type, h.hearing_date, h.hearing_status, h.hearing_outcome
            FROM Hearing h
            JOIN `Case` c ON h.case_id = c.case_id
            ORDER BY h.hearing_date DESC
        """)
        for h in hearings:
            cw.writerow([h["hearing_id"], h["case_number"], h["court_room"], h["hearing_type"], h["hearing_date"], h["hearing_status"], h["hearing_outcome"] or ""])
        filename = "judiciary_hearings_report.csv"

    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = f"attachment; filename={filename}"
    output.headers["Content-type"] = "text/csv"
    return no_cache_response(output)
