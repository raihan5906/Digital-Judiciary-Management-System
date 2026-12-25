from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort, make_response
from ..auth_utils import login_required, roles_required, no_cache_response
from ..db import query_db, execute_db
from ..services import log_audit

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")

@orders_bp.route("/")
@login_required
def list_orders():
    role = session.get("role_name", "").upper()
    judge_id = session.get("judge_id")
    lawyer_id = session.get("lawyer_id")

    base_query = """
        SELECT co.*, c.case_number, c.title as case_title, c.case_type,
               u.full_name as judge_name
        FROM Court_Order co
        JOIN `Case` c ON co.case_id = c.case_id
        JOIN Judge j ON co.judge_id = j.judge_id
        JOIN System_User u ON j.user_id = u.user_id
        WHERE 1=1
    """
    params = []

    if role == "JUDGE":
        base_query += " AND co.judge_id = %s"
        params.append(judge_id)
    elif role == "LAWYER":
        base_query += " AND EXISTS (SELECT 1 FROM Case_Lawyer cl WHERE cl.case_id = co.case_id AND cl.lawyer_id = %s AND cl.status = 'ACTIVE')"
        params.append(lawyer_id)

    base_query += " ORDER BY co.order_date DESC, co.order_id DESC"
    orders = query_db(base_query, tuple(params))

    resp = make_response(render_template("orders/list.html", orders=orders))
    return no_cache_response(resp)

@orders_bp.route("/new", methods=["GET", "POST"])
@roles_required("ADMIN", "JUDGE", "CLERK")
def create_order():
    role = session.get("role_name", "").upper()
    judge_id = session.get("judge_id")

    if request.method == "POST":
        case_id = request.form.get("case_id")
        hearing_id = request.form.get("hearing_id") or None
        order_type = request.form.get("order_type")
        order_title = request.form.get("order_title", "").strip()
        summary = request.form.get("summary", "").strip()
        full_text = request.form.get("full_text", "").strip()
        is_public = 1 if request.form.get("is_public") == "1" else 0
        order_status = request.form.get("order_status", "SIGNED")

        target_judge_id = judge_id
        if not target_judge_id:
            case_row = query_db('SELECT judge_id FROM `Case` WHERE case_id = %s', (case_id,), one=True)
            target_judge_id = case_row["judge_id"] if case_row else 1

        order_seq = query_db("SELECT COUNT(*) as c FROM Court_Order WHERE case_id = %s", (case_id,), one=True)["c"] + 1
        case_num = query_db('SELECT case_number FROM `Case` WHERE case_id = %s', (case_id,), one=True)["case_number"]
        order_number = f"ORD-{case_num}-{order_seq:02d}"

        order_id = execute_db("""
            INSERT INTO Court_Order (case_id, judge_id, hearing_id, order_number, order_type, order_date,
                                     order_title, summary, full_text, order_status, is_public)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (case_id, target_judge_id, hearing_id, order_number, order_type,
              datetime.now().strftime("%Y-%m-%d"), order_title, summary, full_text, order_status, is_public))

        log_audit("Court_Order", order_id, "INSERT", None, {"order_number": order_number, "order_type": order_type})
        flash(f"Court Order #{order_number} successfully registered.", "success")
        return redirect(url_for("cases.view_case", case_id=case_id))

    cases = query_db('SELECT case_id, case_number, title FROM `Case` ORDER BY case_id DESC')
    resp = make_response(render_template("orders/create.html", cases=cases))
    return no_cache_response(resp)
