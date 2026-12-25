import hashlib
import binascii
import functools
from flask import session, redirect, url_for, flash, abort, request, make_response

SALT = b"judicial_salt_2026"

def hash_password(password: str) -> str:
    """PBKDF2-HMAC-SHA256 hash formatted for database storage."""
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), SALT, 100000)
    hex_digest = binascii.hexlify(dk).decode()
    return f"pbkdf2:sha256:100000$judicial_salt_2026${hex_digest}"

def check_password(stored_hash: str, password: str) -> bool:
    """Verifies plaintext password against PBKDF2 formatted hash."""
    if not stored_hash or not password:
        return False
    try:
        parts = stored_hash.split("$")
        if len(parts) == 3:
            salt_str = parts[1].encode("utf-8")
            target_hex = parts[2]
            dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_str, 100000)
            return binascii.hexlify(dk).decode() == target_hex
    except Exception:
        pass
    return False

def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            flash("Authentication required to access court administration.", "error")
            return redirect(url_for("auth.login", next=request.endpoint))
        return view(**kwargs)
    return wrapped_view

def roles_required(*allowed_roles):
    def decorator(view):
        @functools.wraps(view)
        def wrapped_view(**kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "error")
                return redirect(url_for("auth.login"))
            user_role = session.get("role_name", "").upper()
            if user_role not in [r.upper() for r in allowed_roles]:
                abort(403)
            return view(**kwargs)
        return wrapped_view
    return decorator

def no_cache_response(response):
    """Enforce no-store and no-cache on all authenticated endpoints to prevent browser history caching."""
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "-1"
    return response
