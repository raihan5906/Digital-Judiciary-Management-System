from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from ..db import query_db, execute_db
from ..auth_utils import check_password, hash_password, no_cache_response
from ..services import log_audit

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("Username and password are required.", "error")
            return render_template("auth/login.html")

        user = query_db("""
            SELECT u.*, r.role_name
            FROM System_User u
            JOIN Role r ON u.role_id = r.role_id
            WHERE u.username = %s
        """, (username,), one=True)

        if not user or not check_password(user["password_hash"], password):
            flash("Invalid credentials or account suspended.", "error")
            return render_template("auth/login.html")

        if user["status"] != "ACTIVE":
            flash("This account is currently inactive or suspended. Contact Registrar.", "error")
            return render_template("auth/login.html")

        # Session regeneration / secure setup
        session.clear()
        session["user_id"] = user["user_id"]
        session["username"] = user["username"]
        session["full_name"] = user["full_name"]
        session["role_id"] = user["role_id"]
        session["role_name"] = user["role_name"]

        # Resolve judge_id or lawyer_id if applicable
        if user["role_name"] == "JUDGE":
            judge_row = query_db("SELECT judge_id FROM Judge WHERE user_id = %s", (user["user_id"],), one=True)
            if judge_row:
                session["judge_id"] = judge_row["judge_id"]
        elif user["role_name"] == "LAWYER":
            lawyer_row = query_db("SELECT lawyer_id FROM Lawyer WHERE user_id = %s", (user["user_id"],), one=True)
            if lawyer_row:
                session["lawyer_id"] = lawyer_row["lawyer_id"]

        log_audit("System_User", user["user_id"], "ACCESS", None, {"event": "USER_LOGIN", "username": username})
        flash(f"Welcome, {user['full_name']} ({user['role_name']}).", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html")

@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    user_id = session.get("user_id")
    if user_id:
        log_audit("System_User", user_id, "ACCESS", None, {"event": "USER_LOGOUT"})
    session.clear()
    flash("You have been securely logged out.", "info")
    response = redirect(url_for("public.index"))
    return no_cache_response(response)
