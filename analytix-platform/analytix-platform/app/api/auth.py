import hashlib
import secrets
import datetime

from flask import Blueprint, request, jsonify, g, current_app
from marshmallow import Schema, fields, validate, ValidationError

from app import db, limiter
from app.models.user import User
from app.middleware import login_required, generate_token
from app.models.audit_log import AuditLog

auth_bp = Blueprint("auth", __name__)


class LoginSchema(Schema):
    username = fields.String(required=True, validate=validate.Length(min=1, max=80))
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))


class RegisterSchema(Schema):
    email = fields.Email(required=True)
    username = fields.String(required=True, validate=validate.Length(min=3, max=80))
    password = fields.String(required=True, validate=validate.Length(min=12, max=128))
    display_name = fields.String(validate=validate.Length(max=120))
    department = fields.String(validate=validate.Length(max=120))


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("10/minute")
def login():
    schema = LoginSchema()
    try:
        data = schema.load(request.get_json(force=True))
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 400

    user = User.query.filter_by(username=data["username"]).first()
    if not user or not user.check_password(data["password"]):
        return jsonify({"error": "Invalid credentials"}), 401

    if not user.is_active:
        return jsonify({"error": "Account is disabled"}), 403

    token = generate_token(user)
    AuditLog.log(user.id, "login", "user", user.id)

    return jsonify({
        "token": token,
        "user": user.to_dict(),
    })


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("5/hour")
def register():
    schema = RegisterSchema()
    try:
        data = schema.load(request.get_json(force=True))
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 400

    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"error": "Email already registered"}), 409
    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"error": "Username already taken"}), 409

    user = User(
        email=data["email"],
        username=data["username"],
        display_name=data.get("display_name", data["username"]),
        department=data.get("department"),
    )
    user.set_password(data["password"])

    db.session.add(user)
    db.session.commit()

    AuditLog.log(user.id, "register", "user", user.id)

    token = generate_token(user)
    return jsonify({"token": token, "user": user.to_dict()}), 201


@auth_bp.route("/me", methods=["GET"])
@login_required
def get_current_user():
    return jsonify({"user": g.current_user.to_dict()})


@auth_bp.route("/api-key", methods=["POST"])
@login_required
def generate_api_key():
    raw_key = secrets.token_urlsafe(32)
    g.current_user.api_key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    db.session.commit()
    AuditLog.log(g.current_user.id, "generate_api_key", "user", g.current_user.id)
    return jsonify({"api_key": raw_key, "note": "Store this securely, it cannot be retrieved again."})


@auth_bp.route("/change-password", methods=["POST"])
@login_required
@limiter.limit("5/hour")
def change_password():
    data = request.get_json(force=True)
    current_pw = data.get("current_password", "")
    new_pw = data.get("new_password", "")

    if len(new_pw) < 12:
        return jsonify({"error": "Password must be at least 12 characters"}), 400

    if not g.current_user.check_password(current_pw):
        return jsonify({"error": "Current password is incorrect"}), 401

    g.current_user.set_password(new_pw)
    db.session.commit()

    AuditLog.log(g.current_user.id, "change_password", "user", g.current_user.id)
    return jsonify({"message": "Password updated"})
