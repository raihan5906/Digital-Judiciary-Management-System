from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort, make_response
from ..auth_utils import roles_required, hash_password, no_cache_response
from ..db import query_db, execute_db
from ..services import log_audit

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

@admin_bp.route("/users")
@roles_required("ADMIN")
def users():
    user_list = query_db("""
        SELECT u.user_id, u.username, u.email, u.full_name, u.phone, u.status, u.created_at, u.last_login,
               r.role_name
        FROM System_User u
        JOIN Role r ON u.role_id = r.role_id
        ORDER BY u.user_id ASC
    """)
    roles = query_db("SELECT * FROM Role")
    resp = make_response(render_template("admin/users.html", users=user_list, roles=roles))
    return no_cache_response(resp)

@admin_bp.route("/users/create", methods=["POST"])
@roles_required("ADMIN")
def create_user():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    role_id = request.form.get("role_id")
    phone = request.form.get("phone", "").strip()

    if not username or not password or not full_name or not email or not role_id:
        flash("All fields are required.", "error")
        return redirect(url_for("admin.users"))

    # Check existing
    existing = query_db("SELECT user_id FROM System_User WHERE username = %s OR email = %s", (username, email), one=True)
    if existing:
        flash("Username or Email already registered in System_User.", "error")
        return redirect(url_for("admin.users"))

    pw_hash = hash_password(password)
    user_id = execute_db("""
        INSERT INTO System_User (username, password_hash, email, full_name, role_id, phone, status)
        VALUES (%s, %s, %s, %s, %s, %s, 'ACTIVE')
    """, (username, pw_hash, email, full_name, role_id, phone))

    log_audit("System_User", user_id, "INSERT", None, {"username": username, "role_id": role_id})
    flash(f"System User '{username}' created successfully.", "success")
    return redirect(url_for("admin.users"))

@admin_bp.route("/users/<int:user_id>/reset-password", methods=["POST"])
@roles_required("ADMIN")
def reset_password(user_id: int):
    new_password = request.form.get("new_password", "").strip()
    if not new_password or len(new_password) < 6:
        flash("Password must be at least 6 characters.", "error")
        return redirect(url_for("admin.users"))

    pw_hash = hash_password(new_password)
    execute_db("UPDATE System_User SET password_hash = %s WHERE user_id = %s", (pw_hash, user_id))
    log_audit("System_User", user_id, "UPDATE", None, {"event": "PASSWORD_RESET"})
    flash("Password reset successfully.", "success")
    return redirect(url_for("admin.users"))

@admin_bp.route("/audit-logs")
@roles_required("ADMIN")
def audit_logs():
    page = request.args.get("page", 1, type=int)
    table_filter = request.args.get("table")

    base_query = """
        SELECT a.*, u.username, u.full_name, r.role_name
        FROM Audit_Record a
        JOIN System_User u ON a.user_id = u.user_id
        JOIN Role r ON u.role_id = r.role_id
        WHERE 1=1
    """
    params = []
    if table_filter:
        base_query += " AND a.table_name = %s"
        params.append(table_filter)

    base_query += " ORDER BY a.created_at DESC LIMIT 50"
    logs = query_db(base_query, tuple(params))

    tables = query_db("SELECT DISTINCT table_name FROM Audit_Record")
    resp = make_response(render_template("admin/audit.html", logs=logs, tables=tables, selected_table=table_filter))
    return no_cache_response(resp)
