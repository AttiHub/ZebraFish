import logging

from jinja2 import Environment, BaseLoader, select_autoescape

logger = logging.getLogger(__name__)

_jinja_env = Environment(
    loader=BaseLoader(),
    autoescape=select_autoescape(default=True, default_for_string=True),
)


def render_report_template(template_string, context):
    try:
        template = _jinja_env.from_string(template_string)
        return template.render(**context)
    except Exception as e:
        logger.error(f"Template rendering failed: {e}")
        raise ValueError(f"Template error: {e}")


def render_email_body(report_title, row_count, preview_rows=None):
    tmpl = """
    <h2>Report: {{ title }}</h2>
    <p>Generated {{ row_count }} rows.</p>
    {% if rows %}
    <table border="1" cellpadding="4" cellspacing="0">
        <tr>
        {% for key in rows[0].keys() %}
            <th>{{ key }}</th>
        {% endfor %}
        </tr>
        {% for row in rows[:10] %}
        <tr>
        {% for val in row.values() %}
            <td>{{ val }}</td>
        {% endfor %}
        </tr>
        {% endfor %}
    </table>
    {% if rows|length > 10 %}
    <p><em>Showing first 10 of {{ rows|length }} rows.</em></p>
    {% endif %}
    {% endif %}
    """
    return render_report_template(tmpl, {
        "title": report_title,
        "row_count": row_count,
        "rows": preview_rows or [],
    })
