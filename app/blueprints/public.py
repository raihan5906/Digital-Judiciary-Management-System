from flask import Blueprint, render_template, request
from ..db import query_db

public_bp = Blueprint("public", __name__)

@public_bp.route("/")
def index():
    return render_template("public/index.html")

@public_bp.route("/search")
def search():
    query_str = request.args.get("case_number", "").strip()
    case_record = None
    hearings = []
    orders = []
    searched = bool(query_str)

    if query_str:
        # Search ONLY public cases
        case_record = query_db("""
            SELECT c.case_id, c.case_number, c.case_type, c.title, c.filing_date,
                   c.registration_date, c.current_status, c.priority,
                   ct.court_name, ct.room_number,
                   u.full_name as judge_name
            FROM `Case` c
            JOIN Court ct ON c.court_id = ct.court_id
            LEFT JOIN Judge j ON c.judge_id = j.judge_id
            LEFT JOIN System_User u ON j.user_id = u.user_id
            WHERE c.case_number = %s AND c.is_public = 1
        """, (query_str,), one=True)

        if case_record:
            # Only public hearings
            hearings = query_db("""
                SELECT hearing_date, hearing_time, court_room, hearing_type, hearing_status, next_hearing_date
                FROM Hearing
                WHERE case_id = %s AND is_public = 1
                ORDER BY hearing_date DESC
            """, (case_record["case_id"],))

            # Only public orders
            orders = query_db("""
                SELECT order_number, order_type, order_date, order_title, summary
                FROM Court_Order
                WHERE case_id = %s AND is_public = 1
                ORDER BY order_date DESC
            """, (case_record["case_id"],))

    return render_template("public/index.html",
                           query=query_str,
                           case=case_record,
                           hearings=hearings,
                           orders=orders,
                           searched=searched)
