import datetime
import enum

from app import db


class DatasetType(enum.Enum):
    UPLOADED = "uploaded"
    CONNECTED = "connected"
    DERIVED = "derived"


class Dataset(db.Model):
    __tablename__ = "datasets"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(256), nullable=False)
    slug = db.Column(db.String(256), unique=True, nullable=False, index=True)
    description = db.Column(db.Text)
    dataset_type = db.Column(db.Enum(DatasetType), default=DatasetType.UPLOADED)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"))
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    storage_path = db.Column(db.String(512))
    connection_string = db.Column(db.Text)
    table_name = db.Column(db.String(256))
    row_count = db.Column(db.BigInteger)
    size_bytes = db.Column(db.BigInteger)
    schema_version = db.Column(db.Integer, default=1)
    metadata_ = db.Column("metadata", db.JSON, default=dict)
    is_archived = db.Column(db.Boolean, default=False)
    last_synced_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )

    columns = db.relationship("DatasetColumn", backref="dataset", lazy="joined",
                              order_by="DatasetColumn.ordinal_position")
    owner = db.relationship("User", backref="datasets")

    def to_dict(self, include_columns=False):
        result = {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "dataset_type": self.dataset_type.value,
            "workspace_id": self.workspace_id,
            "owner_id": self.owner_id,
            "row_count": self.row_count,
            "size_bytes": self.size_bytes,
            "is_archived": self.is_archived,
            "created_at": self.created_at.isoformat(),
        }
        if include_columns:
            result["columns"] = [c.to_dict() for c in self.columns]
        return result


class DatasetColumn(db.Model):
    __tablename__ = "dataset_columns"

    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey("datasets.id"), nullable=False)
    name = db.Column(db.String(256), nullable=False)
    data_type = db.Column(db.String(64), nullable=False)
    ordinal_position = db.Column(db.Integer, nullable=False)
    is_nullable = db.Column(db.Boolean, default=True)
    is_primary_key = db.Column(db.Boolean, default=False)
    description = db.Column(db.String(512))
    sample_values = db.Column(db.JSON)

    def to_dict(self):
        return {
            "name": self.name,
            "data_type": self.data_type,
            "ordinal_position": self.ordinal_position,
            "is_nullable": self.is_nullable,
            "is_primary_key": self.is_primary_key,
            "description": self.description,
        }
