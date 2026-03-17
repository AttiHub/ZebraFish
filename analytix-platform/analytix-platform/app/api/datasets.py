import os
import uuid
import datetime

from flask import Blueprint, request, jsonify, g, current_app
from werkzeug.utils import secure_filename
from marshmallow import Schema, fields, validate, ValidationError

from app import db, limiter
from app.models.dataset import Dataset, DatasetColumn, DatasetType
from app.models.audit_log import AuditLog
from app.middleware import login_required
from app.services.dataset_processor import process_uploaded_file, infer_schema

datasets_bp = Blueprint("datasets", __name__)


class CreateDatasetSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=256))
    description = fields.String(validate=validate.Length(max=2000))
    workspace_id = fields.Integer()


class ConnectDatasetSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=256))
    description = fields.String()
    connection_string = fields.String(required=True)
    table_name = fields.String(required=True)
    workspace_id = fields.Integer()


def allowed_file(filename):
    return "." in filename and \
           filename.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]


def generate_slug(name):
    import re
    slug = re.sub(r"[^\w\s-]", "", name.lower())
    slug = re.sub(r"[-\s]+", "-", slug).strip("-")
    return f"{slug}-{uuid.uuid4().hex[:8]}"


@datasets_bp.route("", methods=["GET"])
@login_required
def list_datasets():
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 25, type=int), 100)
    workspace_id = request.args.get("workspace_id", type=int)

    query = Dataset.query.filter_by(owner_id=g.current_user.id, is_archived=False)
    if workspace_id:
        query = query.filter_by(workspace_id=workspace_id)

    pagination = query.order_by(Dataset.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "datasets": [d.to_dict() for d in pagination.items],
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    })


@datasets_bp.route("/upload", methods=["POST"])
@login_required
@limiter.limit("10/hour")
def upload_dataset():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        allowed = ", ".join(current_app.config["ALLOWED_EXTENSIONS"])
        return jsonify({"error": f"File type not allowed. Supported: {allowed}"}), 400

    name = request.form.get("name", file.filename.rsplit(".", 1)[0])
    description = request.form.get("description", "")
    workspace_id = request.form.get("workspace_id", type=int)

    safe_name = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex}_{safe_name}"
    upload_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
    file.save(upload_path)

    try:
        file_info = process_uploaded_file(upload_path)
        columns_info = infer_schema(upload_path)
    except Exception as e:
        os.remove(upload_path)
        current_app.logger.error(f"Failed to process upload: {e}")
        return jsonify({"error": "Failed to process file"}), 500

    dataset = Dataset(
        name=name,
        slug=generate_slug(name),
        description=description,
        dataset_type=DatasetType.UPLOADED,
        workspace_id=workspace_id,
        owner_id=g.current_user.id,
        storage_path=upload_path,
        row_count=file_info.get("row_count"),
        size_bytes=os.path.getsize(upload_path),
    )
    db.session.add(dataset)
    db.session.flush()

    for idx, col in enumerate(columns_info):
        db_col = DatasetColumn(
            dataset_id=dataset.id,
            name=col["name"],
            data_type=col["dtype"],
            ordinal_position=idx,
            is_nullable=col.get("nullable", True),
            sample_values=col.get("samples"),
        )
        db.session.add(db_col)

    db.session.commit()
    AuditLog.log(g.current_user.id, "upload_dataset", "dataset", dataset.id)

    return jsonify({"dataset": dataset.to_dict(include_columns=True)}), 201


@datasets_bp.route("/<int:dataset_id>", methods=["GET"])
@login_required
def get_dataset(dataset_id):
    dataset = db.session.get(Dataset, dataset_id)
    if not dataset:
        return jsonify({"error": "Dataset not found"}), 404
    if dataset.owner_id != g.current_user.id and not g.current_user.has_permission("admin"):
        return jsonify({"error": "Access denied"}), 403

    return jsonify({"dataset": dataset.to_dict(include_columns=True)})


@datasets_bp.route("/<int:dataset_id>/preview", methods=["GET"])
@login_required
def preview_dataset(dataset_id):
    dataset = db.session.get(Dataset, dataset_id)
    if not dataset:
        return jsonify({"error": "Dataset not found"}), 404
    if dataset.owner_id != g.current_user.id and not g.current_user.has_permission("admin"):
        return jsonify({"error": "Access denied"}), 403

    limit = min(request.args.get("limit", 50, type=int), 500)

    try:
        from app.services.dataset_processor import read_preview
        rows = read_preview(dataset.storage_path, limit)
    except Exception as e:
        return jsonify({"error": "Could not read dataset"}), 500

    return jsonify({"preview": rows, "total_rows": dataset.row_count})


@datasets_bp.route("/<int:dataset_id>", methods=["DELETE"])
@login_required
def delete_dataset(dataset_id):
    dataset = db.session.get(Dataset, dataset_id)
    if not dataset:
        return jsonify({"error": "Dataset not found"}), 404
    if dataset.owner_id != g.current_user.id:
        return jsonify({"error": "Access denied"}), 403

    if dataset.storage_path and os.path.exists(dataset.storage_path):
        os.remove(dataset.storage_path)

    AuditLog.log(g.current_user.id, "delete_dataset", "dataset", dataset.id,
                 details={"name": dataset.name})

    DatasetColumn.query.filter_by(dataset_id=dataset.id).delete()
    db.session.delete(dataset)
    db.session.commit()

    return jsonify({"message": "Dataset deleted"})
