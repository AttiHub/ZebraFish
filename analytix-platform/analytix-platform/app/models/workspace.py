import datetime

from app import db


class Workspace(db.Model):
    __tablename__ = "workspaces"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(256), nullable=False)
    slug = db.Column(db.String(256), unique=True, nullable=False)
    description = db.Column(db.Text)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    settings = db.Column(db.JSON, default=dict)
    is_archived = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )

    members = db.relationship("WorkspaceMember", backref="workspace", lazy="joined")
    reports = db.relationship("Report", backref="workspace", lazy="dynamic")
    datasets = db.relationship("Dataset", backref="workspace", lazy="dynamic")

    def user_can_access(self, user_id):
        if self.owner_id == user_id:
            return True
        return any(m.user_id == user_id and m.is_active for m in self.members)

    def user_role(self, user_id):
        if self.owner_id == user_id:
            return "owner"
        member = next((m for m in self.members if m.user_id == user_id and m.is_active), None)
        return member.role if member else None

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "owner_id": self.owner_id,
            "member_count": len([m for m in self.members if m.is_active]),
            "created_at": self.created_at.isoformat(),
        }


class WorkspaceMember(db.Model):
    __tablename__ = "workspace_members"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role = db.Column(db.String(20), default="viewer")
    is_active = db.Column(db.Boolean, default=True)
    invited_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    joined_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    user = db.relationship("User", foreign_keys=[user_id], backref="workspace_memberships")

    __table_args__ = (db.UniqueConstraint("workspace_id", "user_id"),)
