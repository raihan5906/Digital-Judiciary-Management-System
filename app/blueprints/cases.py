from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort, make_response, jsonify
from ..auth_utils import login_required, roles_required, no_cache_response
from ..db import query_db, execute_db, mongo_store
from ..services import log_audit, record_status_change, generate_case_number

cases_bp = Blueprint("cases", __name__, url_prefix="/cases")


def can_access_case(case_id: int) -> bool:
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


def _resolve_or_create_party(mode: str, existing_id: str | None, full_name: str, party_type: str, id_number: str, label: str):
    """Returns (party_id, error_message, created_party_dict)."""
    if mode == "manual":
        if not full_name or not party_type or not id_number:
            return None, f"All fields (Full Name, Party Type, and ID Number) are required for {label}.", None

        existing = query_db(
            "SELECT party_id, full_name, party_type, identification_number FROM Party WHERE LOWER(TRIM(identification_number)) = LOWER(TRIM(%s))",
            (id_number,),
            one=True,
        )
        if existing:
            return None, f'{label} with ID "{id_number}" already exists ({existing["full_name"]}). Please select from the dropdown.', None

        new_party_id = execute_db(
            """
            INSERT INTO Party (full_name, party_type, identification_number)
            VALUES (%s, %s, %s)
            """,
            (full_name, party_type, id_number),
        )
        log_audit("Party", new_party_id, "INSERT", None, {
            "party_id": new_party_id,
            "full_name": full_name,
            "party_type": party_type,
            "identification_number": id_number,
        })
        return new_party_id, None, {
            "party_id": new_party_id,
            "full_name": full_name,
            "party_type": party_type,
            "identification_number": id_number,
        }

    if not existing_id:
        return None, f"{label} is required.", None
    return int(existing_id), None, None


@cases_bp.route("/")
@login_required
def list_cases():
    role = session.get("role_name", "").upper()
    judge_id = session.get("judge_id")
    lawyer_id = session.get("lawyer_id")

    status_filter = request.args.get("status")
    type_filter = request.args.get("type")
    search_q = request.args.get("q", "").strip()

    base_query = """
        SELECT c.*, ct.court_name, ct.room_number,
               u.full_name as judge_name
        FROM `Case` c
        JOIN Court ct ON c.court_id = ct.court_id
        LEFT JOIN Judge j ON c.judge_id = j.judge_id
        LEFT JOIN System_User u ON j.user_id = u.user_id
        WHERE 1=1
    """
    params = []

    if role == "JUDGE":
        base_query += " AND c.judge_id = %s"
        params.append(judge_id)
    elif role == "LAWYER":
        base_query += " AND EXISTS (SELECT 1 FROM Case_Lawyer cl WHERE cl.case_id = c.case_id AND cl.lawyer_id = %s AND cl.status = 'ACTIVE')"
        params.append(lawyer_id)

    if status_filter:
        base_query += " AND c.current_status = %s"
        params.append(status_filter)
    if type_filter:
        base_query += " AND c.case_type = %s"
        params.append(type_filter)
    if search_q:
        base_query += " AND (c.case_number LIKE %s OR c.title LIKE %s)"
        params.extend([f"%{search_q}%", f"%{search_q}%"])

    base_query += " ORDER BY c.case_id DESC"
    cases = query_db(base_query, tuple(params))

    resp = make_response(render_template("cases/list.html",
                                         cases=cases,
                                         status_filter=status_filter,
                                         type_filter=type_filter,
                                         search_q=search_q))
    return no_cache_response(resp)


@cases_bp.route("/parties/add", methods=["POST"])
@roles_required("ADMIN", "CLERK")
def add_party_api():
    data = request.get_json(silent=True) or request.form
    full_name = (data.get("full_name") or "").strip()
    party_type = (data.get("party_type") or "").strip()
    id_number = (data.get("identification_number") or "").strip()

    if not full_name or not party_type or not id_number:
        return jsonify({"ok": False, "message": "Full Name, Party Type, and ID Number are all required."}), 400

    existing = query_db(
        "SELECT party_id, full_name, party_type, identification_number FROM Party WHERE LOWER(TRIM(identification_number)) = LOWER(TRIM(%s))",
        (id_number,),
        one=True,
    )
    if existing:
        return jsonify({
            "ok": False,
            "message": f'Party with ID "{id_number}" already exists ({existing["full_name"]}).'
        }), 409

    new_party_id = execute_db(
        """
        INSERT INTO Party (full_name, party_type, identification_number)
        VALUES (%s, %s, %s)
        """,
        (full_name, party_type, id_number),
    )
    log_audit("Party", new_party_id, "INSERT", None, {
        "party_id": new_party_id,
        "full_name": full_name,
        "party_type": party_type,
        "identification_number": id_number,
    })
    return jsonify({
        "ok": True,
        "party": {
            "party_id": new_party_id,
            "full_name": full_name,
            "party_type": party_type,
            "identification_number": id_number,
        }
    }), 201


@cases_bp.route("/new", methods=["GET", "POST"])
@roles_required("ADMIN", "CLERK")
def create_case():
    courts = query_db("SELECT court_id, court_code, court_name FROM Court WHERE status = 'ACTIVE'")
    judges = query_db("""
        SELECT j.judge_id, u.full_name, j.specialization
        FROM Judge j
        JOIN System_User u ON j.user_id = u.user_id
        WHERE j.status = 'ACTIVE'
    """)
    parties = query_db("SELECT party_id, full_name, party_type, identification_number FROM Party ORDER BY full_name ASC")
    lawyers = query_db("""
        SELECT l.lawyer_id, u.full_name, l.bar_registration_number
        FROM Lawyer l
        JOIN System_User u ON l.user_id = u.user_id
        WHERE l.status = 'PRACTICING'
    """)

    if request.method == "POST":
        court_id = request.form.get("court_id")
        judge_id = request.form.get("judge_id") or None
        case_type = request.form.get("case_type")
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        priority = request.form.get("priority", "NORMAL")
        is_public = 1 if request.form.get("is_public") == "1" else 0
        advocate_id = request.form.get("advocate_id") or None

        pet_mode = request.form.get("petitioner_mode", "existing")
        petitioner_id = request.form.get("petitioner_id")
        pet_full_name = request.form.get("petitioner_full_name", "").strip()
        pet_party_type = request.form.get("petitioner_party_type", "").strip()
        pet_id_number = request.form.get("petitioner_id_number", "").strip()

        resp_mode = request.form.get("respondent_mode", "existing")
        respondent_id = request.form.get("respondent_id")
        resp_full_name = request.form.get("respondent_full_name", "").strip()
        resp_party_type = request.form.get("respondent_party_type", "").strip()
        resp_id_number = request.form.get("respondent_id_number", "").strip()

        if not court_id or not case_type or not title or not description:
            flash("Court, Case Type, Case Title, and Description are required fields.", "error")
            return render_template("cases/create.html", courts=courts, judges=judges, parties=parties, lawyers=lawyers)

        resolved_pet_id, pet_err, _ = _resolve_or_create_party(
            pet_mode, petitioner_id, pet_full_name, pet_party_type, pet_id_number, "Petitioner / Plaintiff"
        )
        if pet_err:
            flash(pet_err, "error")
            return render_template("cases/create.html", courts=courts, judges=judges, parties=parties, lawyers=lawyers)

        resolved_resp_id, resp_err, _ = _resolve_or_create_party(
            resp_mode, respondent_id, resp_full_name, resp_party_type, resp_id_number, "Respondent / Defendant"
        )
        if resp_err:
            flash(resp_err, "error")
            return render_template("cases/create.html", courts=courts, judges=judges, parties=parties, lawyers=lawyers)

        case_number = generate_case_number(case_type, int(court_id))
        today = datetime.now().strftime("%Y-%m-%d")
        creator_id = session.get("user_id")

        try:
            case_id = execute_db("""
                INSERT INTO `Case` (case_number, court_id, judge_id, case_type, title, description,
                                    filing_date, registration_date, current_status, priority, is_public, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'REGISTERED', %s, %s, %s)
            """, (case_number, court_id, judge_id, case_type, title, description, today, today, priority, is_public, creator_id))

            if resolved_pet_id:
                execute_db("""
                    INSERT INTO Case_Party (case_id, party_id, party_role, advocate_id, is_primary)
                    VALUES (%s, %s, 'PETITIONER', %s, 1)
                """, (case_id, resolved_pet_id, advocate_id))
            if resolved_resp_id:
                execute_db("""
                    INSERT INTO Case_Party (case_id, party_id, party_role, advocate_id, is_primary)
                    VALUES (%s, %s, 'RESPONDENT', NULL, 1)
                """, (case_id, resolved_resp_id))

            if advocate_id:
                execute_db("""
                    INSERT INTO Case_Lawyer (case_id, lawyer_id, representation_type, appointed_date, status)
                    VALUES (%s, %s, 'LEAD_COUNSEL', %s, 'ACTIVE')
                """, (case_id, advocate_id, today))

            execute_db("""
                INSERT INTO Case_Status_History (case_id, previous_status, new_status, change_reason, changed_by_user_id, changed_at)
                VALUES (%s, 'NEW_FILING', 'REGISTERED', 'Initial case registration upon verification of institution docket', %s, %s)
            """, (case_id, creator_id, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")))

            log_audit("Case", case_id, "INSERT", None, {"case_number": case_number, "title": title, "case_id": case_id})

            flash(f"Case successfully registered! Case Number: {case_number} (System ID: #{case_id})", "success")
            return redirect(url_for("cases.view_case", case_id=case_id))

        except Exception as e:
            flash(f"Error registering case: {str(e)}", "error")

    resp = make_response(render_template("cases/create.html", courts=courts, judges=judges, parties=parties, lawyers=lawyers))
    return no_cache_response(resp)


@cases_bp.route("/<int:case_id>")
@login_required
def view_case(case_id: int):
    if not can_access_case(case_id):
        abort(403)

    case_row = query_db("""
        SELECT c.*, ct.court_name, ct.room_number, ct.location,
               u.full_name as judge_name, u.email as judge_email,
               cu.full_name as creator_name
        FROM `Case` c
        JOIN Court ct ON c.court_id = ct.court_id
        LEFT JOIN Judge j ON c.judge_id = j.judge_id
        LEFT JOIN System_User u ON j.user_id = u.user_id
        LEFT JOIN System_User cu ON c.created_by = cu.user_id
        WHERE c.case_id = %s
    """, (case_id,), one=True)

    if not case_row:
        abort(404)

    parties = query_db("""
        SELECT cp.case_party_id, cp.party_role, cp.is_primary,
               p.party_id, p.full_name, p.party_type, p.identification_number, p.phone, p.email, p.address, p.is_confidential,
               u.full_name as advocate_name
        FROM Case_Party cp
        JOIN Party p ON cp.party_id = p.party_id
        LEFT JOIN Lawyer l ON cp.advocate_id = l.lawyer_id
        LEFT JOIN System_User u ON l.user_id = u.user_id
        WHERE cp.case_id = %s
    """, (case_id,))

    lawyers = query_db("""
        SELECT cl.case_lawyer_id, cl.representation_type, cl.appointed_date, cl.status,
               l.lawyer_id, l.bar_registration_number, l.specialization, l.phone,
               u.full_name as lawyer_name, u.email as lawyer_email
        FROM Case_Lawyer cl
        JOIN Lawyer l ON cl.lawyer_id = l.lawyer_id
        JOIN System_User u ON l.user_id = u.user_id
        WHERE cl.case_id = %s
    """, (case_id,))

    hearings = query_db("""
        SELECT h.*, u.full_name as judge_name
        FROM Hearing h
        JOIN Judge j ON h.judge_id = j.judge_id
        JOIN System_User u ON j.user_id = u.user_id
        WHERE h.case_id = %s
        ORDER BY h.hearing_date DESC, h.hearing_time DESC
    """, (case_id,))

    orders = query_db("""
        SELECT co.*, u.full_name as judge_name
        FROM Court_Order co
        JOIN Judge j ON co.judge_id = j.judge_id
        JOIN System_User u ON j.user_id = u.user_id
        WHERE co.case_id = %s
        ORDER BY co.order_date DESC
    """, (case_id,))

    status_history = query_db("""
        SELECT csh.*, u.full_name as changed_by_name
        FROM Case_Status_History csh
        JOIN System_User u ON csh.changed_by_user_id = u.user_id
        WHERE csh.case_id = %s
        ORDER BY csh.changed_at DESC
    """, (case_id,))

    mongo_docs = []
    try:
        mongo_docs = list(mongo_store.get_collection("document_metadata").find({"case_id": case_id}))
    except Exception:
        pass

    audit_records = query_db("""
        SELECT a.*, u.full_name as actor_name
        FROM Audit_Record a
        JOIN System_User u ON a.user_id = u.user_id
        WHERE a.table_name = 'Case' AND a.record_id = %s
        ORDER BY a.created_at DESC
    """, (case_id,))

    resp = make_response(render_template("cases/detail.html",
                                         case=case_row,
                                         parties=parties,
                                         lawyers=lawyers,
                                         hearings=hearings,
                                         orders=orders,
                                         status_history=status_history,
                                         mongo_docs=mongo_docs,
                                         audit_records=audit_records))
    return no_cache_response(resp)


@cases_bp.route("/<int:case_id>/status", methods=["POST"])
@roles_required("ADMIN", "JUDGE", "CLERK")
def update_status(case_id: int):
    if not can_access_case(case_id):
        abort(403)

    case_row = query_db('SELECT current_status FROM `Case` WHERE case_id = %s', (case_id,), one=True)
    if not case_row:
        abort(404)

    new_status = request.form.get("new_status")
    reason = request.form.get("reason", "").strip()

    if not new_status or not reason:
        flash("New status and judicial reason are required.", "error")
        return redirect(url_for("cases.view_case", case_id=case_id))

    record_status_change(case_id, case_row["current_status"], new_status, reason, session["user_id"])
    flash(f"Case status transitioned to {new_status}.", "success")
    return redirect(url_for("cases.view_case", case_id=case_id))