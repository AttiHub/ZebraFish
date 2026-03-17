import logging

from app import db
from app.models.workspace import Workspace, WorkspaceMember
from app.models.report import Report
from app.models.dataset import Dataset

logger = logging.getLogger(__name__)

ROLE_HIERARCHY = {
    "owner": 100,
    "admin": 80,
    "editor": 60,
    "viewer": 20,
}


def check_resource_access(user, resource_type, resource_id, required_level="viewer"):
    required_rank = ROLE_HIERARCHY.get(required_level, 0)

    if user.has_permission("admin"):
        return True

    if resource_type == "report":
        report = db.session.get(Report, resource_id)
        if not report:
            return False
        if report.owner_id == user.id:
            return True
        if report.is_public and required_rank <= ROLE_HIERARCHY["viewer"]:
            return True
        if report.workspace_id:
            return check_workspace_role(user.id, report.workspace_id, required_level)
        return False

    elif resource_type == "dataset":
        dataset = db.session.get(Dataset, resource_id)
        if not dataset:
            return False
        if dataset.owner_id == user.id:
            return True
        if dataset.workspace_id:
            return check_workspace_role(user.id, dataset.workspace_id, required_level)
        return False

    elif resource_type == "workspace":
        return check_workspace_role(user.id, resource_id, required_level)

    return False


def check_workspace_role(user_id, workspace_id, required_level="viewer"):
    workspace = db.session.get(Workspace, workspace_id)
    if not workspace:
        return False
    if workspace.owner_id == user_id:
        return True

    member = WorkspaceMember.query.filter_by(
        workspace_id=workspace_id, user_id=user_id, is_active=True
    ).first()
    if not member:
        return False

    member_rank = ROLE_HIERARCHY.get(member.role, 0)
    required_rank = ROLE_HIERARCHY.get(required_level, 0)
    return member_rank >= required_rank


def share_report(report_id, target_workspace_id, user):
    report = db.session.get(Report, report_id)
    if not report:
        raise ValueError("Report not found")
    if report.owner_id != user.id and not user.has_permission("admin"):
        raise PermissionError("Only the report owner can share it")

    if not check_workspace_role(user.id, target_workspace_id, "editor"):
        raise PermissionError("You must be an editor in the target workspace")

    report.workspace_id = target_workspace_id
    db.session.commit()
    return report


def transfer_ownership(resource_type, resource_id, new_owner_id, current_user):
    if not current_user.has_permission("admin"):
        raise PermissionError("Only admins can transfer ownership")

    if resource_type == "report":
        resource = db.session.get(Report, resource_id)
    elif resource_type == "dataset":
        resource = db.session.get(Dataset, resource_id)
    elif resource_type == "workspace":
        resource = db.session.get(Workspace, resource_id)
    else:
        raise ValueError(f"Unknown resource type: {resource_type}")

    if not resource:
        raise ValueError("Resource not found")

    resource.owner_id = new_owner_id
    db.session.commit()
    return resource
