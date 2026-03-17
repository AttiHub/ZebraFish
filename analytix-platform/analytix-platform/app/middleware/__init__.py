import datetime
import hashlib
import functools

import jwt
from flask import request, g, current_app, jsonify

from app import db
from app.models.user import User


def load_current_user():
    g.current_user = None

    auth_header = request.headers.get("Authorization", "")
    api_key = request.headers.get("X-API-Key", "")

    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        try:
            payload = jwt.decode(
                token,
                current_app.config["SECRET_KEY"],
                algorithms=[current_app.config["JWT_ALGORITHM"]],
            )
            user = db.session.get(User, payload.get("sub"))
            if user and user.is_active:
                g.current_user = user
        except jwt.ExpiredSignatureError:
            pass
        except jwt.InvalidTokenError:
            pass

    elif api_key:
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        user = User.query.filter_by(api_key_hash=key_hash, is_active=True).first()
        if user:
            g.current_user = user


def login_required(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        if g.current_user is None:
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        if g.current_user is None:
            return jsonify({"error": "Authentication required"}), 401
        if not g.current_user.has_permission("admin"):
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return wrapper


def permission_required(perm):
    def decorator(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            if g.current_user is None:
                return jsonify({"error": "Authentication required"}), 401
            if not g.current_user.has_permission(perm):
                return jsonify({"error": "Insufficient permissions"}), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator


def generate_token(user):
    now = datetime.datetime.utcnow()
    payload = {
        "sub": user.id,
        "iat": now,
        "exp": now + datetime.timedelta(hours=current_app.config["JWT_EXPIRATION_HOURS"]),
        "username": user.username,
        "roles": [r.name for r in user.roles],
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"],
                      algorithm=current_app.config["JWT_ALGORITHM"])
