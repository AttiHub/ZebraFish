import logging
import datetime

from celery import Celery

logger = logging.getLogger(__name__)

celery = Celery("analytix")


def configure_celery(app):
    celery.conf.update(
        broker_url=app.config["CELERY_BROKER_URL"],
        result_backend=app.config.get("REDIS_URL"),
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
    )

    class ContextTask(celery.Task):
        abstract = True

        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery


@celery.task(bind=True, max_retries=3, default_retry_delay=60)
def run_scheduled_report(self, scheduled_report_id):
    from app import db
    from app.models.report import ScheduledReport, Report
    from app.services.query_engine import execute_report_query
    from app.services.export import export_report_data
    from app.services.notifications import send_email_notification

    scheduled = db.session.get(ScheduledReport, scheduled_report_id)
    if not scheduled or not scheduled.is_enabled:
        return {"status": "skipped"}

    report = db.session.get(Report, scheduled.report_id)
    if not report:
        return {"status": "report_not_found"}

    try:
        result = execute_report_query(report.query_text, report.parameters, report.dataset_id)

        if scheduled.export_format and result.get("rows"):
            filepath = export_report_data(result, fmt=scheduled.export_format)

        if scheduled.recipients:
            send_email_notification(
                scheduled.recipients,
                f"Scheduled Report: {report.title}",
                f"Report generated with {result.get('row_count', 0)} rows.",
                attachments=[filepath] if filepath else None,
            )

        scheduled.last_run_at = datetime.datetime.utcnow()
        scheduled.last_status = "success"
        db.session.commit()

        return {"status": "success", "row_count": result.get("row_count", 0)}

    except Exception as exc:
        scheduled.last_status = "failed"
        db.session.commit()
        logger.error(f"Scheduled report {scheduled_report_id} failed: {exc}")
        raise self.retry(exc=exc)


@celery.task
def cleanup_expired_exports(max_age_hours=48):
    import os
    import glob
    from flask import current_app

    export_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "exports")
    if not os.path.exists(export_dir):
        return {"cleaned": 0}

    cutoff = datetime.datetime.utcnow() - datetime.timedelta(hours=max_age_hours)
    cleaned = 0

    for fpath in glob.glob(os.path.join(export_dir, "*")):
        mtime = datetime.datetime.fromtimestamp(os.path.getmtime(fpath))
        if mtime < cutoff:
            os.remove(fpath)
            cleaned += 1

    return {"cleaned": cleaned}
