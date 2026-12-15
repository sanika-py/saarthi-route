from models import now_utc


def now():
    """Server clock for read-time evidence evaluation; tests replace it to move time."""
    return now_utc()
