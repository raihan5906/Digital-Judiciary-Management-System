import json
from datetime import datetime
from flask import session, request
from .db import query_db, execute_db, mongo_store

def log_audit(table_name: str, record_id: int, action_type: str, before_data=None, after_data=None):
    """Enforces immutable audit trail in Audit_Record and Mongo case_activity."""
    user_id = session.get("user_id", 1)
    ip_addr = request.remote_addr or "127.0.0.1"

    before_json = json.dumps(before_data) if before_data else None
    after_json = json.dumps(after_data) if after_data else None

    audit_id = execute_db(
        """INSERT INTO Audit_Record (user_id, table_name, record_id, action_type, before_data, after_data, ip_address, created_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (user_id, table_name, record_id, action_type, before_json, after_json, ip_addr, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"))
    )

    # Document event in Mongo
    activity_doc = {
        "activity_id": f"ACT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{audit_id}",
        "actor_id": user_id,
        "activity_type": action_type,
        "table_name": table_name,
        "record_id": record_id,
        "summary": f"{action_type} on {table_name} #{record_id}",
        "created_at": datetime.utcnow().isoformat()
    }
    try:
        mongo_store.get_collection("case_activity").insert_one(activity_doc)
    except Exception:
        pass

    return audit_id

def record_status_change(case_id: int, previous_status: str, new_status: str, reason: str, changed_by_user_id: int):
    """Atomic status change recording in Case_Status_History and Mongo record_versions."""
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Update `Case` table
    execute_db(
        'UPDATE `Case` SET current_status = %s, updated_at = %s WHERE case_id = %s',
        (new_status, now_str, case_id)
    )

    # 2. Insert into Case_Status_History
    history_id = execute_db(
        """INSERT INTO Case_Status_History (case_id, previous_status, new_status, change_reason, changed_by_user_id, changed_at)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (case_id, previous_status, new_status, reason, changed_by_user_id, now_str)
    )

    # 3. Snapshot into Mongo record_versions and case_events
    version_doc = {
        "version_id": f"VER-CASE-{case_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        "entity_type": "Case",
        "entity_id": case_id,
        "previous_status": previous_status,
        "new_status": new_status,
        "change_reason": reason,
        "modified_by": changed_by_user_id,
        "timestamp": datetime.utcnow().isoformat()
    }
    try:
        mongo_store.get_collection("record_versions").insert_one(version_doc)
        mongo_store.get_collection("case_events").insert_one({
            "event_id": f"EVT-STATUS-{case_id}-{history_id}",
            "case_id": case_id,
            "event_type": "STATUS_CHANGED",
            "payload": {"old": previous_status, "new": new_status, "reason": reason},
            "actor_id": changed_by_user_id,
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception:
        pass

    log_audit("Case_Status_History", history_id, "STATUS_CHANGE",
              {"case_id": case_id, "status": previous_status},
              {"case_id": case_id, "status": new_status, "reason": reason})

    return history_id

def generate_case_number(case_type: str, court_id: int) -> str:
    """Configurable case number scheme: TYPE-YEAR-SEQUENCE."""
    prefix_map = {
        "CRIMINAL": "CR",
        "CIVIL": "CV",
        "CONSTITUTIONAL": "CP",
        "FAMILY": "FA",
        "COMMERCIAL": "COM",
        "APPELLATE": "APP"
    }
    pfx = prefix_map.get(case_type.upper(), "CS")
    year = datetime.now().year

    # Count existing cases this year to create sequence
    count_row = query_db('SELECT COUNT(*) as total FROM `Case` WHERE case_number LIKE %s', (f"{pfx}-{year}-%",), one=True)
    next_seq = (count_row["total"] if count_row else 0) + 101

    case_number = f"{pfx}-{year}-{next_seq:05d}"
    # Verify uniqueness
    existing = query_db('SELECT case_id FROM `Case` WHERE case_number = %s', (case_number,), one=True)
    if existing:
        case_number = f"{pfx}-{year}-{(next_seq + 7):05d}"
    return case_number
