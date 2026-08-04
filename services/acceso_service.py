"""Minimal administration access without user accounts."""

import hmac

from config.config import get_settings


def validate_admin_code(code: str) -> bool:
    """Check the configured evaluator code without persisting credentials."""
    return bool(code) and hmac.compare_digest(code, get_settings().admin_access_code)
