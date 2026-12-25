from flask import Blueprint, render_template, request, abort
from ..db import query_db, mongo_store

public_bp = Blueprint("public", __name__)

RESTRICTED_CLASSIFICATIONS = {"JUDICIAL_RESTRICTED", "CONFIDENTIAL", "RESTRICTED", "SEALED"}


def _fetch_public_evidence(case_id):
    """Fetch only non-restricted evidence metadata from MongoStore document_metadata."""
    evidence_items = []
    try:
        col = mongo_store.get_collection("document_metadata")
        docs = list(col.find({"case_id": case_id}))
        for doc in docs:
            classification = (doc.get("access_classification") or "").upper()
            if classification in RESTRICTED_CLASSIFICATIONS:
                continue
            if doc.get("is_confidential") or doc.get("is_public") == 0:
                continue

            evidence_items.append({
                "document_id": doc.get("document_id") or "-",
                "hearing_id": doc.get("hearing_id"),
                "title": doc.get("title") or doc.get("filename") or "Exhibit",
                "document_type": doc.get("document_type") or "DOCUMENT",
                "filename": doc.get("filename") or "-",
                "mime_type": doc.get("mime_type") or "-",
                "file_size": doc.get("file_size") or 0,
                "upload_timestamp": doc.get("upload_timestamp") or doc.get("created_at") or "-",
                "checksum": doc.get("checksum") or "",
                "access_classification": classification or "PUBLIC",
                "description": doc.get("description") or "",
            })
    except Exception:
        evidence_items = []
    return evidence_items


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
        case_record = query_db("""
            SELECT c.case_id, c.case_number, c.case_type, c.title, c.filing_date,
                   c.registration_date, c.current_status, c.priority,
                   ct.court_name, ct.room_number,
                   u.full_name AS judge_name
            FROM `Case` c
            JOIN Court ct ON c.court_id = ct.court_id
            LEFT JOIN Judge j ON c.judge_id = j.judge_id
            LEFT JOIN System_User u ON j.user_id = u.user_id
            WHERE c.case_number = %s AND c.is_public = 1
        """, (query_str,), one=True)

        if case_record:
            hearings = query_db("""
                SELECT hearing_date, hearing_time, court_room, hearing_type,
                       hearing_status, next_hearing_date
                FROM Hearing
                WHERE case_id = %s AND is_public = 1
                ORDER BY hearing_date DESC, hearing_time DESC
            """, (case_record["case_id"],))

            orders = query_db("""
                SELECT order_number, order_type, order_date, order_title, summary
                FROM Court_Order
                WHERE case_id = %s AND is_public = 1
                ORDER BY order_date DESC
            """, (case_record["case_id"],))

    return render_template(
        "public/index.html",
        query=query_str,
        case=case_record,
        hearings=hearings,
        orders=orders,
        searched=searched,
    )


@public_bp.route("/case/<path:case_number>")
def case_detail(case_number):
    clean_case_number = (case_number or "").strip()
    if not clean_case_number:
        abort(404)

    case_record = query_db("""
        SELECT c.case_id, c.case_number, c.case_type, c.title, c.description,
               c.filing_date, c.registration_date, c.current_status, c.priority,
               c.updated_at,
               ct.court_code, ct.court_name, ct.jurisdiction, ct.room_number,
               ct.status AS court_status,
               j.judge_id, j.bench_designation, j.specialization AS judge_specialization,
               j.appointment_date, j.status AS judge_status,
               u.full_name AS judge_name,
               cr.full_name AS creator_name
        FROM `Case` c
        JOIN Court ct ON c.court_id = ct.court_id
        LEFT JOIN Judge j ON c.judge_id = j.judge_id
        LEFT JOIN System_User u ON j.user_id = u.user_id
        LEFT JOIN System_User cr ON c.created_by = cr.user_id
        WHERE c.case_number = %s AND c.is_public = 1
    """, (clean_case_number,), one=True)

    if not case_record:
        abort(404)

    case_id = case_record["case_id"]

    parties = query_db("""
        SELECT p.full_name, p.party_type, cp.party_role, cp.is_primary,
               lu.full_name AS advocate_name
        FROM Case_Party cp
        JOIN Party p ON cp.party_id = p.party_id
        LEFT JOIN Lawyer l ON cp.advocate_id = l.lawyer_id
        LEFT JOIN System_User lu ON l.user_id = lu.user_id
        WHERE cp.case_id = %s AND p.is_confidential = 0
        ORDER BY cp.is_primary DESC, p.full_name ASC
    """, (case_id,))

    lawyers = query_db("""
        SELECT cl.representation_type, cl.appointed_date, cl.status AS assignment_status,
               l.bar_registration_number, l.specialization, l.status AS lawyer_status,
               u.full_name AS lawyer_name
        FROM Case_Lawyer cl
        JOIN Lawyer l ON cl.lawyer_id = l.lawyer_id
        JOIN System_User u ON l.user_id = u.user_id
        WHERE cl.case_id = %s
        ORDER BY cl.appointed_date ASC
    """, (case_id,))

    hearings = query_db("""
        SELECT h.hearing_id, h.hearing_date, h.hearing_time, h.court_room,
               h.hearing_type, h.hearing_status, h.next_hearing_date,
               h.judge_directions, h.hearing_outcome, h.adjournment_reason,
               u.full_name AS hearing_judge_name
        FROM Hearing h
        LEFT JOIN Judge j ON h.judge_id = j.judge_id
        LEFT JOIN System_User u ON j.user_id = u.user_id
        WHERE h.case_id = %s AND h.is_public = 1
        ORDER BY h.hearing_date DESC, h.hearing_time DESC
    """, (case_id,))

    orders = query_db("""
        SELECT o.order_number, o.order_type, o.order_date, o.order_title,
               o.summary, o.full_text, o.order_status, o.document_reference,
               u.full_name AS signing_judge_name
        FROM Court_Order o
        LEFT JOIN Judge j ON o.judge_id = j.judge_id
        LEFT JOIN System_User u ON j.user_id = u.user_id
        WHERE o.case_id = %s AND o.is_public = 1
        ORDER BY o.order_date DESC
    """, (case_id,))

    status_history = query_db("""
        SELECT csh.previous_status, csh.new_status, csh.change_reason,
               csh.changed_at, u.full_name AS changed_by_name
        FROM Case_Status_History csh
        LEFT JOIN System_User u ON csh.changed_by_user_id = u.user_id
        WHERE csh.case_id = %s
        ORDER BY csh.changed_at DESC
    """, (case_id,))

    evidence_items = _fetch_public_evidence(case_id)

    return render_template(
        "public/case_details.html",
        case=case_record,
        parties=parties,
        lawyers=lawyers,
        hearings=hearings,
        orders=orders,
        status_history=status_history,
        evidence_items=evidence_items,
    )