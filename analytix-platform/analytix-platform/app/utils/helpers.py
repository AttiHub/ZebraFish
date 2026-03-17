from flask import request


def paginate_query(query, default_per_page=25, max_per_page=100):
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", default_per_page, type=int), max_per_page)
    return query.paginate(page=page, per_page=per_page, error_out=False)


def parse_sort_params(allowed_fields, default_field="created_at", default_order="desc"):
    sort_by = request.args.get("sort_by", default_field)
    order = request.args.get("order", default_order).lower()

    if sort_by not in allowed_fields:
        sort_by = default_field
    if order not in ("asc", "desc"):
        order = default_order

    return sort_by, order


def format_file_size(size_bytes):
    if size_bytes is None:
        return "unknown"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size_bytes) < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"
