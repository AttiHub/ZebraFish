import datetime
import enum

from app import db


class ReportStatus(enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class Report(db.Model):
    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    query_text = db.Column(db.Text, nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"))
    dataset_id = db.Column(db.Integer, db.ForeignKey("datasets.id"))
    status = db.Column(db.Enum(ReportStatus), default=ReportStatus.DRAFT)
    visualization_config = db.Column(db.JSON, default=dict)
    parameters = db.Column(db.JSON, default=dict)
    is_public = db.Column(db.Boolean, default=False)
    run_count = db.Column(db.Integer, default=0)
    last_run_at = db.Column(db.DateTime)
    last_run_duration_ms = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )

    versions = db.relationship(
        "ReportVersion", backref="report", lazy="dynamic", order_by="ReportVersion.version_num.desc()"
    )

    def to_dict(self, include_query=False):
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "owner_id": self.owner_id,
            "workspace_id": self.workspace_id,
            "dataset_id": self.dataset_id,
            "status": self.status.value,
            "is_public": self.is_public,
            "run_count": self.run_count,
            "last_run_at": self.last_run_at.isoformat() if self.last_run_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_query:
            data["query_text"] = self.query_text
            data["parameters"] = self.parameters
            data["visualization_config"] = self.visualization_config
        return data


class ReportVersion(db.Model):
    __tablename__ = "report_versions"

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey("reports.id"), nullable=False)
    version_num = db.Column(db.Integer, nullable=False)
    query_text = db.Column(db.Text, nullable=False)
    parameters = db.Column(db.JSON, default=dict)
    change_note = db.Column(db.String(512))
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("report_id", "version_num"),)


class ScheduledReport(db.Model):
    __tablename__ = "scheduled_reports"

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey("reports.id"), nullable=False)
    cron_expression = db.Column(db.String(100), nullable=False)
    recipients = db.Column(db.JSON, default=list)
    export_format = db.Column(db.String(20), default="csv")
    is_enabled = db.Column(db.Boolean, default=True)
    last_run_at = db.Column(db.DateTime)
    last_status = db.Column(db.String(20))
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    report = db.relationship("Report", backref="schedules")
