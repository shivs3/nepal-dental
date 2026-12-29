"""Opening hours are stored as {mon: {open, close, is_closed}, ...}; a missing day means unknown."""
import datetime

from django.utils import timezone

DAYS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')


def _parse(value):
    try:
        return datetime.time.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def is_open_at(hours, when=None):
    """True or False at `when` (default now, Nepal time), or None when unknown."""
    if not isinstance(hours, dict) or not hours:
        return None
    when = timezone.localtime(when) if when else timezone.localtime()
    now = when.time()
    index = when.weekday()
    today = hours.get(DAYS[index])
    yesterday = hours.get(DAYS[index - 1])

    # Hours that run past midnight, e.g. 20:00-02:00.
    if isinstance(yesterday, dict) and not yesterday.get('is_closed'):
        start, end = _parse(yesterday.get('open')), _parse(yesterday.get('close'))
        if start and end and end < start and now < end:
            return True

    if not isinstance(today, dict):
        return None
    if today.get('is_closed'):
        return False
    start, end = _parse(today.get('open')), _parse(today.get('close'))
    if start is None or end is None:
        return None
    if end < start:
        return now >= start
    return start <= now <= end


def is_open_weekend(hours):
    """Saturday is Nepal's weekly holiday."""
    day = (hours or {}).get('sat')
    return bool(isinstance(day, dict) and not day.get('is_closed') and day.get('open'))


def day_to_text(day):
    """'09:00-18:00', 'closed', or '' when unknown."""
    if not isinstance(day, dict):
        return ''
    if day.get('is_closed'):
        return 'closed'
    return f'{day["open"]}-{day["close"]}' if day.get('open') and day.get('close') else ''


def text_to_day(text):
    """The opposite of day_to_text. None means unknown; raises ValueError when it cannot be read."""
    text = str(text or '').strip().lower()
    if not text:
        return None
    if text in ('closed', 'off'):
        return {'is_closed': True}
    parts = [p.strip().zfill(5) for p in text.replace('–', '-').split('-')]
    if len(parts) != 2 or not all(_parse(p) and len(p) == 5 for p in parts):
        raise ValueError(f'"{text}" is not a time range such as 09:00-18:00, or "closed".')
    return {'open': parts[0], 'close': parts[1], 'is_closed': False}
