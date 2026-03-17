import re


def validate_email(email):
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def validate_cron(expression):
    parts = expression.strip().split()
    if len(parts) != 5:
        return False

    ranges = [
        (0, 59),
        (0, 23),
        (1, 31),
        (1, 12),
        (0, 7),
    ]

    for part, (lo, hi) in zip(parts, ranges):
        if part == "*":
            continue
        if "/" in part:
            base, step = part.split("/", 1)
            if not step.isdigit():
                return False
            if base != "*" and not base.isdigit():
                return False
            continue
        if "-" in part:
            start, end = part.split("-", 1)
            if not start.isdigit() or not end.isdigit():
                return False
            if not (lo <= int(start) <= hi and lo <= int(end) <= hi):
                return False
            continue
        if "," in part:
            for item in part.split(","):
                if not item.isdigit() or not (lo <= int(item) <= hi):
                    return False
            continue
        if part.isdigit():
            if not (lo <= int(part) <= hi):
                return False
            continue
        return False

    return True


def sanitize_string(value, max_length=256):
    if not isinstance(value, str):
        return ""
    value = value.strip()
    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", value)
    return value[:max_length]
