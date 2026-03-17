import re

from flask import Blueprint, request, jsonify, g

from app import db
from app.models.workspace import Workspace, WorkspaceMember
from app.models.user import User
from app.models.audit_log import AuditLog
from app.middleware import login_required

workspaces_bp = Blueprint("workspaces", __name__)


def slugify(text):
    text = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[-\s]+", "-", text).strip("-")


@workspaces_bp.route("", methods=["GET"])
@login_required
def list_workspaces():
    owned = Workspace.query.filter_by(owner_id=g.current_user.id, is_archived=False).all()
    memberships = WorkspaceMember.query.filter_by(
        user_id=g.current_user.id, is_active=True
    ).all()
    member_ws_ids = [m.workspace_id for m in memberships]
    member_workspaces = Workspace.query.filter(
        Workspace.id.in_(member_ws_ids), Workspace.is_archived == False
    ).all() if member_ws_ids else []

    all_ws = {ws.id: ws for ws in owned + member_workspaces}
    return jsonify({"workspaces": [ws.to_dict() for ws in all_ws.values()]})


@workspaces_bp.route("", methods=["POST"])
@login_required
def create_workspace():
    data = request.get_json(force=True)
    name = data.get("name", "").strip()
    if not name or len(name) > 256:
        return jsonify({"error": "Invalid workspace name"}), 400

    slug = slugify(name)
    counter = 0
    original_slug = slug
    while Workspace.query.filter_by(slug=slug).first():
        counter += 1
        slug = f"{original_slug}-{counter}"

    workspace = Workspace(
        name=name,
        slug=slug,
        description=data.get("description", ""),
        owner_id=g.current_user.id,
        settings=data.get("settings", {}),
    )
    db.session.add(workspace)
    db.session.commit()

    AuditLog.log(g.current_user.id, "create_workspace", "workspace", workspace.id)
    return jsonify({"workspace": workspace.to_dict()}), 201


@workspaces_bp.route("/<int:workspace_id>", methods=["GET"])
@login_required
def get_workspace(workspace_id):
    workspace = db.session.get(Workspace, workspace_id)
    if not workspace:
        return jsonify({"error": "Workspace not found"}), 404
    if not workspace.user_can_access(g.current_user.id):
        return jsonify({"error": "Access denied"}), 403

    members = []
    for m in workspace.members:
        if m.is_active:
            user = db.session.get(User, m.user_id)
            members.append({
                "user_id": m.user_id,
                "username": user.username if user else "unknown",
                "role": m.role,
                "joined_at": m.joined_at.isoformat() if m.joined_at else None,
            })

    result = workspace.to_dict()
    result["members"] = members
    return jsonify({"workspace": result})


@workspaces_bp.route("/<int:workspace_id>/invite", methods=["POST"])
@login_required
def invite_member(workspace_id):
    workspace = db.session.get(Workspace, workspace_id)
    if not workspace:
        return jsonify({"error": "Workspace not found"}), 404

    user_role = workspace.user_role(g.current_user.id)
    if user_role not in ("owner", "admin"):
        return jsonify({"error": "Only admins can invite members"}), 403

    data = request.get_json(force=True)
    target_username = data.get("username", "").strip()
    role = data.get("role", "viewer")

    if role not in ("viewer", "editor", "admin"):
        return jsonify({"error": "Invalid role"}), 400

    target_user = User.query.filter_by(username=target_username).first()
    if not target_user:
        return jsonify({"error": "User not found"}), 404

    existing = WorkspaceMember.query.filter_by(
        workspace_id=workspace.id, user_id=target_user.id
    ).first()
    if existing:
        if existing.is_active:
            return jsonify({"error": "User is already a member"}), 409
        existing.is_active = True
        existing.role = role
    else:
        member = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=target_user.id,
            role=role,
            invited_by=g.current_user.id,
        )
        db.session.add(member)

    db.session.commit()
    AuditLog.log(g.current_user.id, "invite_member", "workspace", workspace.id,
                 details={"invited_user": target_username, "role": role})

    return jsonify({"message": f"{target_username} invited as {role}"})


@workspaces_bp.route("/<int:workspace_id>/members/<int:user_id>", methods=["DELETE"])
@login_required
def remove_member(workspace_id, user_id):
    workspace = db.session.get(Workspace, workspace_id)
    if not workspace:
        return jsonify({"error": "Workspace not found"}), 404

    user_role = workspace.user_role(g.current_user.id)
    if user_role not in ("owner", "admin") and user_id != g.current_user.id:
        return jsonify({"error": "Permission denied"}), 403

    if user_id == workspace.owner_id:
        return jsonify({"error": "Cannot remove workspace owner"}), 400

    member = WorkspaceMember.query.filter_by(
        workspace_id=workspace.id, user_id=user_id
    ).first()
    if not member:
        return jsonify({"error": "Member not found"}), 404

    member.is_active = False
    db.session.commit()
    return jsonify({"message": "Member removed"})
