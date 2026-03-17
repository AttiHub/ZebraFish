import datetime

import bcrypt
from sqlalchemy import event

from app import db


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    description = db.Column(db.String(256))
    permissions = db.Column(db.JSON, default=dict)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    def has_permission(self, perm):
        return self.permissions.get(perm, False)


class UserRole(db.Model):
    __tablename__ = "user_roles"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), primary_key=True)
    granted_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    granted_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    display_name = db.Column(db.String(120))
    department = db.Column(db.String(120))
    is_active = db.Column(db.Boolean, default=True)
    is_service_account = db.Column(db.Boolean, default=False)
    last_login = db.Column(db.DateTime)
    failed_login_count = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime)
    api_key_hash = db.Column(db.String(128))
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )

    roles = db.relationship("Role", secondary="user_roles", backref="users", lazy="joined")
    reports = db.relationship("Report", backref="owner", lazy="dynamic")

    def set_password(self, password):
        salt = bcrypt.gensalt(rounds=12)
        self.password_hash = bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def check_password(self, password):
        if self.locked_until and self.locked_until > datetime.datetime.utcnow():
            return False
        result = bcrypt.checkpw(password.encode("utf-8"), self.password_hash.encode("utf-8"))
        if not result:
            self.failed_login_count += 1
            if self.failed_login_count >= 5:
                self.locked_until = datetime.datetime.utcnow() + datetime.timedelta(minutes=30)
            db.session.commit()
        else:
            self.failed_login_count = 0
            self.last_login = datetime.datetime.utcnow()
            db.session.commit()
        return result

    def has_permission(self, perm):
        return any(role.has_permission(perm) for role in self.roles)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "display_name": self.display_name,
            "department": self.department,
            "is_active": self.is_active,
            "roles": [r.name for r in self.roles],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


@event.listens_for(User, "before_insert")
def normalize_email(mapper, connection, target):
    if target.email:
        target.email = target.email.lower().strip()
