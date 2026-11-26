"""Input and boundary validation utilities for Smart Life Planner."""

import re


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def parse_positive_float(value: object, field_name: str, allow_zero: bool = False) -> float:
    """Parse and validate a numeric float value."""
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{field_name} must be a valid number.")
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(f"{field_name} cannot be empty.")
        number = float(cleaned)
    elif isinstance(value, (int, float)):
        number = float(value)
    else:
        raise ValueError(f"{field_name} must be a valid number.")

    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"{field_name} must be a finite number.")

    if allow_zero:
        if number < 0:
            raise ValueError(f"{field_name} cannot be negative.")
    else:
        if number <= 0:
            raise ValueError(f"{field_name} must be greater than zero.")
    return number


def parse_positive_int(
    value: object,
    field_name: str,
    allow_zero: bool = False,
    max_value: int | None = None,
) -> int:
    """Parse and validate an integer value with optional lower and upper bounds."""
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{field_name} must be a whole number.")
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(f"{field_name} cannot be empty.")
        if not re.fullmatch(r"[+-]?\d+", cleaned):
            raise ValueError(f"{field_name} must be a whole number.")
        number = int(cleaned)
    elif isinstance(value, int):
        number = value
    else:
        raise ValueError(f"{field_name} must be a whole number.")

    if allow_zero:
        if number < 0:
            raise ValueError(f"{field_name} cannot be negative.")
    else:
        if number <= 0:
            raise ValueError(f"{field_name} must be greater than zero.")

    if max_value is not None and number > max_value:
        raise ValueError(f"{field_name} cannot exceed {max_value}.")
    return number


def validate_days_and_nights(days: int, nights: int, max_days: int = 60) -> tuple[int, int]:
    """Validate trip days and nights relationship (0 nights allowed, nights <= days)."""
    valid_days = parse_positive_int(days, "Days", allow_zero=False, max_value=max_days)
    valid_nights = parse_positive_int(nights, "Nights", allow_zero=True, max_value=valid_days)
    if valid_nights > valid_days:
        raise ValueError("Nights cannot be greater than days.")
    return valid_days, valid_nights


def validate_non_empty_text(value: object, field_name: str) -> str:
    """Ensure a text field is a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} cannot be empty.")
    return value.strip()


def validate_email(email: str) -> str:
    """Validate basic email format for developer configuration."""
    cleaned = validate_non_empty_text(email, "Email")
    if not EMAIL_PATTERN.match(cleaned):
        raise ValueError("Invalid email address format.")
    return cleaned