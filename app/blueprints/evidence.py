import os
import uuid
import hashlib
from datetime import datetime
from flask import Blueprint, request, redirect, url_for, session, flash, abort, send_file, current_app, make_response
from werkzeug.utils import secure_filename
from ..auth_utils import login_required, roles_required, no_cache_response
from ..db import query_db, mongo_store
from ..services import log_audit

evidence_bp = Blueprint("evidence", __name__, url_prefix="/evidence")

# MIME Magic Number Header signatures for strict file validation
MAGIC_SIGNATURES = {
    b"%PDF": ("application/pdf", "pdf"),
    b"\x89PNG\r\n\x1a\n": ("image/png", "png"),
    b"\xff\xd8\xff": ("image/jpeg", "jpg"),
    b"PK\x03\x04": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"),
}

def detect_mime(stream_header: bytes) -> tuple[str, str]:
    for sig, info in MAGIC_SIGNATURES.items():
        if stream_header.startswith(sig):
            return info
    return ("", "")

def can_access_evidence(case_id: int) -> bool:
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

def resolve_storage_path(storage_path: str | None) -> str | None:
    if not storage_path:
        return None
    if os.path.isabs(storage_path):
        return storage_path
    base_dir = current_app.config.get("BASE_DIR") or os.path.abspath(os.path.join(current_app.root_path, ".."))
    candidate = os.path.join(base_dir, storage_path)
    if os.path.exists(candidate):
        return candidate
    return storage_path

@evidence_bp.route("/upload", methods=["POST"])
@roles_required("ADMIN", "JUDGE", "LAWYER", "CLERK")
def upload_file():
    case_id = request.form.get("case_id", type=int)
    hearing_id = request.form.get("hearing_id", type=int)
    doc_title = request.form.get("title", "").strip()
    doc_type = request.form.get("document_type", "EXHIBIT")
    classification = request.form.get("access_classification", "CONFIDENTIAL")
    description = request.form.get("description", "").strip()

    if not case_id or not doc_title:
        flash("Case ID and Document Title are required.", "error")
        return redirect(request.referrer or url_for("dashboard.index"))

    if not can_access_evidence(case_id):
        abort(403)

    if "file" not in request.files:
        flash("No file was submitted.", "error")
        return redirect(request.referrer or url_for("dashboard.index"))

    file = request.files["file"]
    if not file or not file.filename:
        flash("Empty filename submitted.", "error")
        return redirect(request.referrer or url_for("dashboard.index"))

    # Read first 16 bytes for magic check
    header = file.read(16)
    file.seek(0)
    detected_mime, safe_ext = detect_mime(header)
    if not detected_mime:
        flash("Invalid file format. Only PDF, PNG, JPEG, and DOCX are permitted.", "error")
        return redirect(request.referrer or url_for("dashboard.index"))

    raw_bytes = file.read()
    file_size = len(raw_bytes)
    sha256_hash = hashlib.sha256(raw_bytes).hexdigest()

    # Generate safe random filename to prevent path traversal
    safe_filename = f"evd_{uuid.uuid4().hex}.{safe_ext}"

    upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads")
    case_folder = os.path.join(upload_folder, f"case_{case_id}")
    os.makedirs(case_folder, exist_ok=True)
    target_path = os.path.join(case_folder, safe_filename)

    with open(target_path, "wb") as f:
        f.write(raw_bytes)

    doc_id = f"DOC-{case_id}-{uuid.uuid4().hex[:8].upper()}"
    cleaned_original_name = secure_filename(file.filename) or f"{doc_id}.{safe_ext}"

    metadata_doc = {
        "document_id": doc_id,
        "case_id": case_id,
        "hearing_id": hearing_id,
        "title": doc_title,
        "document_type": doc_type,
        "original_filename": cleaned_original_name,
        "filename": safe_filename,
        "mime_type": detected_mime,
        "file_size": file_size,
        "storage_path": target_path,
        "uploader_user_id": session["user_id"],
        "upload_timestamp": datetime.utcnow().isoformat(),
        "checksum": sha256_hash,
        "access_classification": classification,
        "description": description
    }

    try:
        mongo_store.get_collection("document_metadata").insert_one(metadata_doc)
    except Exception:
        pass

    log_audit("document_metadata", case_id, "INSERT", None, {"document_id": doc_id, "title": doc_title})
    flash(f"Evidence document '{doc_title}' securely archived.", "success")
    return redirect(request.referrer or url_for("cases.view_case", case_id=case_id))

@evidence_bp.route("/download/<document_id>")
@login_required
def download_file(document_id: str):
    doc = None
    try:
        doc = mongo_store.get_collection("document_metadata").find_one({"document_id": document_id})
    except Exception:
        pass

    if not doc:
        abort(404)

    if not can_access_evidence(doc["case_id"]):
        abort(403)

    resolved_path = resolve_storage_path(doc.get("storage_path"))
    if not resolved_path or not os.path.exists(resolved_path):
        flash("Physical evidence document file not found on storage node.", "error")
        return redirect(url_for("cases.view_case", case_id=doc["case_id"]))

    download_name = doc.get("original_filename") or doc.get("filename") or os.path.basename(resolved_path)
    log_audit("document_metadata", doc["case_id"], "ACCESS", None, {"event": "DOCUMENT_DOWNLOAD", "doc_id": document_id})
    response = make_response(
        send_file(
            resolved_path,
            mimetype=doc.get("mime_type", "application/octet-stream"),
            download_name=download_name
        )
    )
    return no_cache_response(response)