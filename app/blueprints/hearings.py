from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort, make_response
from ..auth_utils import login_required, roles_required, no_cache_response
from ..db import query_db, execute_db, mongo_store
from ..services import log_audit

hearings_bp = Blueprint("hearings", __name__, url_prefix="/hearings")

def can_access_hearing(case_id: int) -> bool:
    role = session.get("role_name", "").upper()
    if role in ["ADMIN", "CLERK"]:
        return True
    if role == "JUDGE":
        judge_id = session.get("judge_id")
        row = query_db('SELECT judge_id FROM `Case` WHERE case_id = %s', (case_id,), one=True)
        return bool(row and row["judge_id"] == judge_id)
    if role == "LAWYER":
        lawyer_id = session.get("lawyer_id")
        row = query_db("""
            SELECT 1 FROM Case_Lawyer WHERE case_id = %s AND lawyer_id = %s AND status = 'ACTIVE'
        """, (case_id, lawyer_id), one=True)
        return bool(row)
    return False

@hearings_bp.route("/")
@login_required
def list_hearings():
    role = session.get("role_name", "").upper()
    judge_id = session.get("judge_id")
    lawyer_id = session.get("lawyer_id")

    base_query = """
        SELECT h.*, c.case_number, c.title as case_title, c.case_type,
               u.full_name as judge_name, ct.court_name
        FROM Hearing h
        JOIN `Case` c ON h.case_id = c.case_id
        JOIN Court ct ON h.court_id = ct.court_id
        JOIN Judge j ON h.judge_id = j.judge_id
        JOIN System_User u ON j.user_id = u.user_id
        WHERE 1=1
    """
    params = []

    if role == "JUDGE":
        base_query += " AND h.judge_id = %s"
        params.append(judge_id)
    elif role == "LAWYER":
        base_query += " AND EXISTS (SELECT 1 FROM Case_Lawyer cl WHERE cl.case_id = h.case_id AND cl.lawyer_id = %s AND cl.status = 'ACTIVE')"
        params.append(lawyer_id)

    status_filter = request.args.get("status")
    if status_filter:
        base_query += " AND h.hearing_status = %s"
        params.append(status_filter)

    base_query += " ORDER BY h.hearing_date DESC, h.hearing_time DESC"
    hearings = query_db(base_query, tuple(params))

    resp = make_response(render_template("hearings/list.html", hearings=hearings, status_filter=status_filter))
    return no_cache_response(resp)

@hearings_bp.route("/<int:hearing_id>")
@login_required
def view_hearing(hearing_id: int):
    hearing = query_db("""
        SELECT h.*, c.case_number, c.title as case_title, c.case_type, c.current_status as case_status,
               ct.court_name, ct.room_number as ct_room,
               u.full_name as judge_name, u.email as judge_email
        FROM Hearing h
        JOIN `Case` c ON h.case_id = c.case_id
        JOIN Court ct ON h.court_id = ct.court_id
        JOIN Judge j ON h.judge_id = j.judge_id
        JOIN System_User u ON j.user_id = u.user_id
        WHERE h.hearing_id = %s
    """, (hearing_id,), one=True)

    if not hearing:
        abort(404)

    if not can_access_hearing(hearing["case_id"]):
        abort(403)

    # Linked Orders
    orders = query_db("""
        SELECT order_id, order_number, order_type, order_date, order_title, summary, order_status
        FROM Court_Order
        WHERE hearing_id = %s
    """, (hearing_id,))

    # Flexible proceeding events from MongoDB hearing_events
    mongo_events = []
    try:
        mongo_events = list(mongo_store.get_collection("hearing_events").find({"hearing_id": hearing_id}))
    except Exception:
        pass

    # Documents attached to this hearing
    hearing_docs = []
    try:
        hearing_docs = list(mongo_store.get_collection("document_metadata").find({"hearing_id": hearing_id}))
    except Exception:
        pass

    # Parties in case for dropdowns
    parties = query_db("""
        SELECT p.party_id, p.full_name, cp.party_role
        FROM Case_Party cp
        JOIN Party p ON cp.party_id = p.party_id
        WHERE cp.case_id = %s
    """, (hearing["case_id"],))

    resp = make_response(render_template("hearings/detail.html",
                                         hearing=hearing,
                                         orders=orders,
                                         mongo_events=mongo_events,
                                         hearing_docs=hearing_docs,
                                         parties=parties))
    return no_cache_response(resp)

@hearings_bp.route("/<int:hearing_id>/proceeding", methods=["POST"])
@roles_required("ADMIN", "JUDGE", "CLERK")
def add_proceeding_entry(hearing_id: int):
    hearing = query_db("SELECT case_id FROM Hearing WHERE hearing_id = %s", (hearing_id,), one=True)
    if not hearing or not can_access_hearing(hearing["case_id"]):
        abort(403)

    entry_type = request.form.get("entry_type", "TESTIMONY")
    witness_name = request.form.get("witness_name", "").strip()
    party_presenting = request.form.get("party_presenting", "").strip()
    testimony_summary = request.form.get("testimony_summary", "").strip()
    objections_raised = request.form.get("objections_raised", "").strip()
    counsel_name = request.form.get("counsel_name", "").strip()
    counsel_argument = request.form.get("counsel_argument", "").strip()
    judge_directions = request.form.get("judge_directions", "").strip()

    proceeding_entry = {
        "entry_type": entry_type,
        "witness_name": witness_name,
        "party_presenting": party_presenting,
        "testimony_summary": testimony_summary,
        "objections_raised": objections_raised,
        "judge_directions": judge_directions,
        "counsel_arguments": []
    }
    if counsel_name or counsel_argument:
        proceeding_entry["counsel_arguments"].append({
            "counsel": counsel_name,
            "argument": counsel_argument
        })

    event_doc = {
        "event_id": f"HE-{hearing_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        "hearing_id": hearing_id,
        "case_id": hearing["case_id"],
        "event_type": "PROCEEDING_ENTRY",
        "proceedings_entry": proceeding_entry,
        "recorded_by_user_id": session["user_id"],
        "timestamp": datetime.utcnow().isoformat()
    }

    try:
        mongo_store.get_collection("hearing_events").insert_one(event_doc)
    except Exception:
        pass

    log_audit("Hearing", hearing_id, "UPDATE", None, {"event": "PROCEEDING_ENTRY_ADDED", "entry_type": entry_type})
    flash("Proceeding entry recorded in court record.", "success")
    return redirect(url_for("hearings.view_hearing", hearing_id=hearing_id))

@hearings_bp.route("/<int:hearing_id>/outcome", methods=["POST"])
@roles_required("ADMIN", "JUDGE")
def record_outcome(hearing_id: int):
    hearing = query_db("SELECT case_id FROM Hearing WHERE hearing_id = %s", (hearing_id,), one=True)
    if not hearing or not can_access_hearing(hearing["case_id"]):
        abort(403)

    status = request.form.get("hearing_status")
    outcome = request.form.get("hearing_outcome", "").strip()
    directions = request.form.get("judge_directions", "").strip()
    next_date = request.form.get("next_hearing_date") or None
    adjournment = request.form.get("adjournment_reason", "").strip() or None

    execute_db("""
        UPDATE Hearing
        SET hearing_status = %s, hearing_outcome = %s, judge_directions = %s,
            next_hearing_date = %s, adjournment_reason = %s
        WHERE hearing_id = %s
    """, (status, outcome, directions, next_date, adjournment, hearing_id))

    log_audit("Hearing", hearing_id, "UPDATE", None, {"status": status, "outcome": outcome})
    flash("Hearing outcome and judicial directions updated.", "success")
    return redirect(url_for("hearings.view_hearing", hearing_id=hearing_id))
