"""Input validation helpers."""
from datetime import datetime

from .config import PERIOD_RE


class ValidationError(ValueError):
    pass


def require(value, label):
    value = (value or "").strip()
    if not value:
        raise ValidationError(f"{label} cannot be empty.")
    return value


def check_pattern(rx, value, label, hint):
    value = require(value, label)
    if not rx.match(value):
        raise ValidationError(f"Invalid {label}. Expected {hint}.")
    return value


def parse_reading(value):
    try:
        num = float(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError("Reading must be numeric.")
    if num < 0:
        raise ValidationError("Reading cannot be negative.")
    return num


def parse_date(value):
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ValidationError("Invalid date. Use YYYY-MM-DD.")


def check_period(period):
    period = require(period, "Billing period")
    if not PERIOD_RE.match(period):
        raise ValidationError("Billing period must be YYYY-MM.")
    return period
