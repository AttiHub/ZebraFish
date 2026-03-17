import json
import logging
import hashlib
import hmac
import datetime

import requests
from flask import current_app

logger = logging.getLogger(__name__)


def send_webhook_notification(url, payload, secret=None):
    headers = {"Content-Type": "application/json"}

    body = json.dumps(payload, default=str)

    if secret:
        signature = hmac.new(
            secret.encode("utf-8"),
            body.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        headers["X-Webhook-Signature"] = f"sha256={signature}"

    timeout = current_app.config.get("WEBHOOK_TIMEOUT", 10)

    try:
        resp = requests.post(url, data=body, headers=headers, timeout=timeout)
        logger.info(f"Webhook sent to {url}: status={resp.status_code}")
        return {"status": resp.status_code, "success": resp.status_code < 400}
    except requests.Timeout:
        logger.warning(f"Webhook timeout: {url}")
        return {"status": None, "success": False, "error": "timeout"}
    except requests.RequestException as e:
        logger.error(f"Webhook failed: {url}: {e}")
        return {"status": None, "success": False, "error": str(e)}


def send_email_notification(recipients, subject, body, attachments=None):
    logger.info(f"Email notification: to={recipients}, subject={subject}")
    return {"sent": True, "recipients": recipients}


def notify_report_complete(report, result, recipients=None):
    payload = {
        "event": "report.completed",
        "report_id": report.id,
        "report_title": report.title,
        "row_count": result.get("row_count", 0),
        "timestamp": datetime.datetime.utcnow().isoformat(),
    }

    if recipients:
        send_email_notification(
            recipients,
            f"Report Ready: {report.title}",
            f"Your report '{report.title}' has finished running with {payload['row_count']} rows."
        )

    return payload
