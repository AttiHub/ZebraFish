import datetime

from flask import Blueprint, request, jsonify, g, current_app

from app import db
from app.models.user import User, Role, UserRole
from app.models.audit_log import AuditLog
from app.middleware import login_required, admin_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/users", methods=["GET"])
@admin_required
def list_users():
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 50, type=int), 200)
    search = request.args.get("q", "").strip()
    department = request.args.get("department")
    active_only = request.args.get("active", "true").lower() == "true"

    query = User.query
    if active_only:
        query = query.filter_by(is_active=True)
    if department:
        query = query.filter_by(department=department)
    if search:
        like_term = f"%{search}%"
        query = query.filter(
            (User.username.ilike(like_term)) |
            (User.email.ilike(like_term)) |
            (User.display_name.ilike(like_term))
        )

    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "users": [u.to_dict() for u in pagination.items],
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    })


@admin_bp.route("/users/<int:user_id>", methods=["PATCH"])
@admin_required
def update_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json(force=True)
    allowed_fields = {"display_name", "department", "is_active"}

    changes = {}
    for field in allowed_fields:
        if field in data:
            old_val = getattr(user, field)
            setattr(user, field, data[field])
            changes[field] = {"old": old_val, "new": data[field]}

    db.session.commit()
    AuditLog.log(g.current_user.id, "admin_update_user", "user", user.id, details=changes)
    return jsonify({"user": user.to_dict()})


@admin_bp.route("/users/<int:user_id>/roles", methods=["POST"])
@admin_required
def assign_role(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json(force=True)
    role_name = data.get("role")
    if not role_name:
        return jsonify({"error": "Role name required"}), 400

    role = Role.query.filter_by(name=role_name).first()
    if not role:
        return jsonify({"error": "Role not found"}), 404

    existing = UserRole.query.filter_by(user_id=user.id, role_id=role.id).first()
    if existing:
        return jsonify({"error": "User already has this role"}), 409

    assignment = UserRole(user_id=user.id, role_id=role.id, granted_by=g.current_user.id)
    db.session.add(assignment)
    db.session.commit()

    AuditLog.log(g.current_user.id, "assign_role", "user", user.id,
                 details={"role": role_name})
    return jsonify({"message": f"Role '{role_name}' assigned to {user.username}"})


@admin_bp.route("/audit-log", methods=["GET"])
@admin_required
def get_audit_log():
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 50, type=int), 200)
    action = request.args.get("action")
    user_id = request.args.get("user_id", type=int)

    query = AuditLog.query
    if action:
        query = query.filter_by(action=action)
    if user_id:
        query = query.filter_by(user_id=user_id)

    pagination = query.order_by(AuditLog.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    entries = []
    for entry in pagination.items:
        entries.append({
            "id": entry.id,
            "user_id": entry.user_id,
            "action": entry.action,
            "resource_type": entry.resource_type,
            "resource_id": entry.resource_id,
            "details": entry.details,
            "ip_address": entry.ip_address,
            "created_at": entry.created_at.isoformat(),
        })

    return jsonify({
        "entries": entries,
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    })


@admin_bp.route("/stats", methods=["GET"])
@admin_required
def system_stats():
    from app.models.report import Report
    from app.models.dataset import Dataset

    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    total_reports = Report.query.count()
    total_datasets = Dataset.query.filter_by(is_archived=False).count()

    recent_logins = AuditLog.query.filter_by(action="login").filter(
        AuditLog.created_at >= datetime.datetime.utcnow() - datetime.timedelta(hours=24)
    ).count()

    return jsonify({
        "users": {"total": total_users, "active": active_users},
        "reports": {"total": total_reports},
        "datasets": {"total": total_datasets},
        "recent_logins_24h": recent_logins,
    })
