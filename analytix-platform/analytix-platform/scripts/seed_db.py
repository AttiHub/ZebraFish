import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models.user import User, Role
from app.models.workspace import Workspace


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        admin_role = Role.query.filter_by(name="admin").first()
        if not admin_role:
            admin_role = Role(
                name="admin",
                description="Full system administrator",
                permissions={"admin": True, "manage_users": True, "manage_workspaces": True},
            )
            db.session.add(admin_role)

        analyst_role = Role.query.filter_by(name="analyst").first()
        if not analyst_role:
            analyst_role = Role(
                name="analyst",
                description="Data analyst with report access",
                permissions={"create_reports": True, "upload_datasets": True},
            )
            db.session.add(analyst_role)

        viewer_role = Role.query.filter_by(name="viewer").first()
        if not viewer_role:
            viewer_role = Role(
                name="viewer",
                description="Read-only access to shared reports",
                permissions={"view_reports": True},
            )
            db.session.add(viewer_role)

        db.session.flush()

        admin_user = User.query.filter_by(username="admin").first()
        if not admin_user:
            admin_user = User(
                email="admin@analytix.local",
                username="admin",
                display_name="System Admin",
                department="Engineering",
            )
            admin_user.set_password("ChangeMe!2024$Secure")
            admin_user.roles.append(admin_role)
            db.session.add(admin_user)

        demo_user = User.query.filter_by(username="analyst1").first()
        if not demo_user:
            demo_user = User(
                email="analyst@analytix.local",
                username="analyst1",
                display_name="Jane Doe",
                department="Data Science",
            )
            demo_user.set_password("AnalystPass!2024$Go")
            demo_user.roles.append(analyst_role)
            db.session.add(demo_user)

        db.session.flush()

        ws = Workspace.query.filter_by(slug="default-workspace").first()
        if not ws:
            ws = Workspace(
                name="Default Workspace",
                slug="default-workspace",
                description="Shared workspace for all analysts",
                owner_id=admin_user.id,
            )
            db.session.add(ws)

        db.session.commit()
        print("Seed complete.")


if __name__ == "__main__":
    seed()
