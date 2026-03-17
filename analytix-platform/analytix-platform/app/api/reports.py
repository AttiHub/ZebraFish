import datetime
import json

from flask import Blueprint, request, jsonify, g, current_app
from marshmallow import Schema, fields, validate, ValidationError

from app import db, limiter
from app.models.report import Report, ReportVersion, ReportStatus, ScheduledReport
from app.models.audit_log import AuditLog
from app.middleware import login_required, permission_required
from app.services.query_engine import execute_report_query
from app.services.cache import get_cached_result, set_cached_result

reports_bp = Blueprint("reports", __name__)


class CreateReportSchema(Schema):
    title = fields.String(required=True, validate=validate.Length(min=1, max=256))
    description = fields.String(validate=validate.Length(max=2000))
    query_text = fields.String(required=True)
    workspace_id = fields.Integer()
    dataset_id = fields.Integer()
    parameters = fields.Dict(keys=fields.String(), values=fields.Raw())
    visualization_config = fields.Dict()


class UpdateReportSchema(Schema):
    title = fields.String(validate=validate.Length(min=1, max=256))
    description = fields.String(validate=validate.Length(max=2000))
    query_text = fields.String()
    parameters = fields.Dict(keys=fields.String(), values=fields.Raw())
    visualization_config = fields.Dict()
    status = fields.String(validate=validate.OneOf(["draft", "published", "archived"]))


@reports_bp.route("", methods=["GET"])
@login_required
def list_reports():
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 25, type=int), 100)
    workspace_id = request.args.get("workspace_id", type=int)
    status = request.args.get("status")

    query = Report.query.filter(
        (Report.owner_id == g.current_user.id) | (Report.is_public == True)
    )

    if workspace_id:
        query = query.filter_by(workspace_id=workspace_id)
    if status:
        query = query.filter_by(status=ReportStatus(status))

    query = query.order_by(Report.updated_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "reports": [r.to_dict() for r in pagination.items],
        "total": pagination.total,
        "page": page,
        "per_page": per_page,
        "pages": pagination.pages,
    })


@reports_bp.route("", methods=["POST"])
@login_required
def create_report():
    schema = CreateReportSchema()
    try:
        data = schema.load(request.get_json(force=True))
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 400

    report = Report(
        title=data["title"],
        description=data.get("description"),
        query_text=data["query_text"],
        owner_id=g.current_user.id,
        workspace_id=data.get("workspace_id"),
        dataset_id=data.get("dataset_id"),
        parameters=data.get("parameters", {}),
        visualization_config=data.get("visualization_config", {}),
    )
    db.session.add(report)
    db.session.flush()

    version = ReportVersion(
        report_id=report.id,
        version_num=1,
        query_text=data["query_text"],
        parameters=data.get("parameters", {}),
        change_note="Initial version",
        created_by=g.current_user.id,
    )
    db.session.add(version)
    db.session.commit()

    AuditLog.log(g.current_user.id, "create_report", "report", report.id)
    return jsonify({"report": report.to_dict(include_query=True)}), 201


@reports_bp.route("/<int:report_id>", methods=["GET"])
@login_required
def get_report(report_id):
    report = db.session.get(Report, report_id)
    if not report:
        return jsonify({"error": "Report not found"}), 404

    if report.owner_id != g.current_user.id and not report.is_public:
        if not g.current_user.has_permission("admin"):
            return jsonify({"error": "Access denied"}), 403

    return jsonify({"report": report.to_dict(include_query=True)})


@reports_bp.route("/<int:report_id>", methods=["PATCH"])
@login_required
def update_report(report_id):
    report = db.session.get(Report, report_id)
    if not report:
        return jsonify({"error": "Report not found"}), 404
    if report.owner_id != g.current_user.id and not g.current_user.has_permission("admin"):
        return jsonify({"error": "Access denied"}), 403

    schema = UpdateReportSchema()
    try:
        data = schema.load(request.get_json(force=True))
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 400

    query_changed = False
    if "query_text" in data and data["query_text"] != report.query_text:
        query_changed = True

    for key, value in data.items():
        if key == "status":
            value = ReportStatus(value)
        setattr(report, key, value)

    if query_changed:
        latest = report.versions.first()
        new_version_num = (latest.version_num + 1) if latest else 1
        version = ReportVersion(
            report_id=report.id,
            version_num=new_version_num,
            query_text=data["query_text"],
            parameters=data.get("parameters", report.parameters),
            change_note=data.get("change_note", "Updated query"),
            created_by=g.current_user.id,
        )
        db.session.add(version)

    db.session.commit()
    AuditLog.log(g.current_user.id, "update_report", "report", report.id)
    return jsonify({"report": report.to_dict(include_query=True)})


@reports_bp.route("/<int:report_id>/run", methods=["POST"])
@login_required
@limiter.limit("30/minute")
def run_report(report_id):
    report = db.session.get(Report, report_id)
    if not report:
        return jsonify({"error": "Report not found"}), 404
    if report.owner_id != g.current_user.id and not report.is_public:
        if not g.current_user.has_permission("admin"):
            return jsonify({"error": "Access denied"}), 403

    runtime_params = request.get_json(silent=True) or {}
    merged_params = {**report.parameters, **runtime_params}

    cache_key = f"report:{report_id}:{json.dumps(merged_params, sort_keys=True)}"
    cached = get_cached_result(cache_key)
    if cached:
        return jsonify({"data": cached, "cached": True})

    start = datetime.datetime.utcnow()
    try:
        result = execute_report_query(report.query_text, merged_params, report.dataset_id)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Report execution failed: {e}")
        return jsonify({"error": "Query execution failed"}), 500

    elapsed = int((datetime.datetime.utcnow() - start).total_seconds() * 1000)

    report.run_count += 1
    report.last_run_at = datetime.datetime.utcnow()
    report.last_run_duration_ms = elapsed
    db.session.commit()

    set_cached_result(cache_key, result, ttl=current_app.config["REPORT_CACHE_TTL"])

    return jsonify({"data": result, "cached": False, "duration_ms": elapsed})


@reports_bp.route("/<int:report_id>", methods=["DELETE"])
@login_required
def delete_report(report_id):
    report = db.session.get(Report, report_id)
    if not report:
        return jsonify({"error": "Report not found"}), 404
    if report.owner_id != g.current_user.id and not g.current_user.has_permission("admin"):
        return jsonify({"error": "Access denied"}), 403

    AuditLog.log(g.current_user.id, "delete_report", "report", report.id,
                 details={"title": report.title})

    ReportVersion.query.filter_by(report_id=report.id).delete()
    ScheduledReport.query.filter_by(report_id=report.id).delete()
    db.session.delete(report)
    db.session.commit()

    return jsonify({"message": "Report deleted"}), 200
