"""ISO date/time filters compare instants, with naive input interpreted as UTC."""
from datetime import datetime, timezone


def parse_time(value):
    if not value or not value.strip():
        return None
    try:
        result = datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
        return result.replace(tzinfo=timezone.utc) if result.tzinfo is None else result.astimezone(timezone.utc)
    except (ValueError, TypeError):
        raise ValueError('Use an ISO date/time, for example 2026-12-04 12:30 (UTC).') from None
