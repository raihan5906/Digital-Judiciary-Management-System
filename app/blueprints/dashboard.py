from flask import Blueprint, render_template, session, make_response
from ..auth_utils import login_required, no_cache_response
from ..db import query_db

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

@dashboard_bp.route("/")
@login_required
def index():
    role = session.get("role_name", "").upper()
    user_id = session.get("user_id")
    judge_id = session.get("judge_id")
    lawyer_id = session.get("lawyer_id")

    metrics = {}
    recent_cases = []
    upcoming_hearings = []
    recent_orders = []

    if role == "ADMIN":
        # System-wide metrics
        total_cases = query_db('SELECT COUNT(*) as c FROM `Case`', one=True)["c"]
        total_courts = query_db('SELECT COUNT(*) as c FROM Court', one=True)["c"]
        total_judges = query_db('SELECT COUNT(*) as c FROM Judge', one=True)["c"]
        total_lawyers = query_db('SELECT COUNT(*) as c FROM Lawyer', one=True)["c"]
        total_hearings = query_db('SELECT COUNT(*) as c FROM Hearing', one=True)["c"]
        total_orders = query_db('SELECT COUNT(*) as c FROM Court_Order', one=True)["c"]
        urgent_cases = query_db('SELECT COUNT(*) as c FROM `Case` WHERE priority = "URGENT"', one=True)["c"]

        metrics = {
            "total_cases": total_cases,
            "total_courts": total_courts,
            "total_judges": total_judges,
            "total_lawyers": total_lawyers,
            "total_hearings": total_hearings,
            "total_orders": total_orders,
            "urgent_cases": urgent_cases
        }

        recent_cases = query_db("""
            SELECT c.case_id, c.case_number, c.case_type, c.title, c.current_status, c.priority, ct.court_name
            FROM `Case` c
            JOIN Court ct ON c.court_id = ct.court_id
            ORDER BY c.created_at DESC LIMIT 5
        """)

        upcoming_hearings = query_db("""
            SELECT h.hearing_id, h.hearing_date, h.hearing_time, h.court_room, h.hearing_type, h.hearing_status,
                   c.case_number, c.title
            FROM Hearing h
            JOIN `Case` c ON h.case_id = c.case_id
            WHERE h.hearing_status = 'SCHEDULED'
            ORDER BY h.hearing_date ASC, h.hearing_time ASC LIMIT 5
        """)

    elif role == "JUDGE":
        # Workload assigned to this specific judge
        assigned_cases = query_db('SELECT COUNT(*) as c FROM `Case` WHERE judge_id = %s', (judge_id,), one=True)["c"]
        scheduled_hearings = query_db('SELECT COUNT(*) as c FROM Hearing WHERE judge_id = %s AND hearing_status = "SCHEDULED"', (judge_id,), one=True)["c"]
        reserved_cases = query_db('SELECT COUNT(*) as c FROM `Case` WHERE judge_id = %s AND current_status = "RESERVED_FOR_JUDGMENT"', (judge_id,), one=True)["c"]
        issued_orders = query_db('SELECT COUNT(*) as c FROM Court_Order WHERE judge_id = %s', (judge_id,), one=True)["c"]

        metrics = {
            "assigned_cases": assigned_cases,
            "scheduled_hearings": scheduled_hearings,
            "reserved_cases": reserved_cases,
            "issued_orders": issued_orders
        }

        recent_cases = query_db("""
            SELECT c.case_id, c.case_number, c.case_type, c.title, c.current_status, c.priority, ct.court_name
            FROM `Case` c
            JOIN Court ct ON c.court_id = ct.court_id
            WHERE c.judge_id = %s
            ORDER BY c.updated_at DESC LIMIT 5
        """, (judge_id,))

        upcoming_hearings = query_db("""
            SELECT h.hearing_id, h.hearing_date, h.hearing_time, h.court_room, h.hearing_type, h.hearing_status,
                   c.case_number, c.title
            FROM Hearing h
            JOIN `Case` c ON h.case_id = c.case_id
            WHERE h.judge_id = %s AND h.hearing_status = 'SCHEDULED'
            ORDER BY h.hearing_date ASC, h.hearing_time ASC LIMIT 5
        """, (judge_id,))

    elif role == "LAWYER":
        # Caseload represented by this lawyer
        represented_cases = query_db("""
            SELECT COUNT(DISTINCT case_id) as c FROM Case_Lawyer
            WHERE lawyer_id = %s AND status = 'ACTIVE'
        """, (lawyer_id,), one=True)["c"]

        my_hearings = query_db("""
            SELECT COUNT(DISTINCT h.hearing_id) as c
            FROM Hearing h
            JOIN Case_Lawyer cl ON h.case_id = cl.case_id
            WHERE cl.lawyer_id = %s AND cl.status = 'ACTIVE' AND h.hearing_status = 'SCHEDULED'
        """, (lawyer_id,), one=True)["c"]

        metrics = {
            "represented_cases": represented_cases,
            "my_hearings": my_hearings
        }

        recent_cases = query_db("""
            SELECT c.case_id, c.case_number, c.case_type, c.title, c.current_status, c.priority, ct.court_name
            FROM `Case` c
            JOIN Court ct ON c.court_id = ct.court_id
            JOIN Case_Lawyer cl ON c.case_id = cl.case_id
            WHERE cl.lawyer_id = %s AND cl.status = 'ACTIVE'
            ORDER BY c.updated_at DESC LIMIT 5
        """, (lawyer_id,))

        upcoming_hearings = query_db("""
            SELECT h.hearing_id, h.hearing_date, h.hearing_time, h.court_room, h.hearing_type, h.hearing_status,
                   c.case_number, c.title
            FROM Hearing h
            JOIN `Case` c ON h.case_id = c.case_id
            JOIN Case_Lawyer cl ON c.case_id = cl.case_id
            WHERE cl.lawyer_id = %s AND cl.status = 'ACTIVE' AND h.hearing_status = 'SCHEDULED'
            ORDER BY h.hearing_date ASC, h.hearing_time ASC LIMIT 5
        """, (lawyer_id,))

    elif role == "CLERK":
        # Operational administrative metrics
        pending_reg = query_db('SELECT COUNT(*) as c FROM `Case` WHERE current_status = "REGISTERED"', one=True)["c"]
        today_hearings = query_db('SELECT COUNT(*) as c FROM Hearing WHERE hearing_status = "SCHEDULED"', one=True)["c"]
        draft_orders = query_db('SELECT COUNT(*) as c FROM Court_Order WHERE order_status = "DRAFT"', one=True)["c"]

        metrics = {
            "pending_registration": pending_reg,
            "scheduled_hearings": today_hearings,
            "draft_orders": draft_orders
        }

        recent_cases = query_db("""
            SELECT c.case_id, c.case_number, c.case_type, c.title, c.current_status, c.priority, ct.court_name
            FROM `Case` c
            JOIN Court ct ON c.court_id = ct.court_id
            ORDER BY c.created_at DESC LIMIT 5
        """)

        upcoming_hearings = query_db("""
            SELECT h.hearing_id, h.hearing_date, h.hearing_time, h.court_room, h.hearing_type, h.hearing_status,
                   c.case_number, c.title
            FROM Hearing h
            JOIN `Case` c ON h.case_id = c.case_id
            WHERE h.hearing_status = 'SCHEDULED'
            ORDER BY h.hearing_date ASC, h.hearing_time ASC LIMIT 5
        """)

    resp = make_response(render_template("dashboard/index.html",
                                         metrics=metrics,
                                         recent_cases=recent_cases,
                                         upcoming_hearings=upcoming_hearings,
                                         role=role))
    return no_cache_response(resp)