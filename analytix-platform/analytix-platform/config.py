import os


class BaseConfig:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-fallback-key-not-for-prod")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRATION_HOURS = 24
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
    ALLOWED_EXTENSIONS = {"csv", "xlsx", "json", "parquet"}
    REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/1")
    RATE_LIMIT_DEFAULT = "200/hour"
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")
    S3_BUCKET = os.environ.get("S3_BUCKET", "")
    S3_REGION = os.environ.get("S3_REGION", "us-east-1")
    WEBHOOK_TIMEOUT = 10
    MAX_QUERY_ROWS = 10000
    REPORT_CACHE_TTL = 3600


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://analytix:analytix_dev@localhost:5432/analytix"
    )
    LOG_LEVEL = "DEBUG"


class StagingConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    LOG_LEVEL = "INFO"
    RATE_LIMIT_DEFAULT = "500/hour"


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    LOG_LEVEL = "WARNING"
    RATE_LIMIT_DEFAULT = "1000/hour"
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True


config_by_name = {
    "development": DevelopmentConfig,
    "staging": StagingConfig,
    "production": ProductionConfig,
}
