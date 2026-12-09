import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape, quoteattr


WFTS_XMLTV_ID = '468990'
WFTS_SCHEDULE_TIME_AHEAD_HOURS = 13
WFTS_TIME_ZONE = ZoneInfo('America/New_York')

_XMLTV_TIME_ATTRIBUTE = re.compile(r'(?P<prefix>(?:start|stop)=")(?P<timestamp>[^"]+)"')
_XMLTV_TIMESTAMP = re.compile(r'(?P<datetime>\d{14})(?P<timezone>\s*[+-]\d{4})?')


def adjust_programme_times(programme_xml, channel_id):
    if channel_id != WFTS_XMLTV_ID:
        return programme_xml

    def shift_timestamp(match):
        timestamp = match.group('timestamp')
        parsed = _XMLTV_TIMESTAMP.fullmatch(timestamp)
        if not parsed:
            raise ValueError(f'Unsupported WFTS XMLTV timestamp: {timestamp}')

        source_time = datetime.strptime(parsed.group('datetime'), '%Y%m%d%H%M%S')
        local_time = source_time - timedelta(hours=WFTS_SCHEDULE_TIME_AHEAD_HOURS)
        shifted = local_time.replace(tzinfo=WFTS_TIME_ZONE).astimezone(timezone.utc)
        return (
            match.group('prefix')
            + shifted.strftime('%Y%m%d%H%M%S')
            + ' +0000'
            + '"'
        )

    adjusted, count = _XMLTV_TIME_ATTRIBUTE.subn(shift_timestamp, programme_xml)
    if count == 0:
        raise ValueError('WFTS programme has no XMLTV start/stop timestamp')
    return adjusted


def generate_continuous_programmes(channel_id, title, now, days=14):
    if now.tzinfo is None:
        raise ValueError('The current time must include a timezone')
    if days < 1:
        raise ValueError('The guide must cover at least one day')

    start_of_day = now.astimezone(timezone.utc).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    escaped_title = escape(title)
    escaped_channel_id = quoteattr(channel_id)
    programmes = []

    for day in range(days):
        start = start_of_day + timedelta(days=day)
        stop = start + timedelta(days=1)
        programmes.append(
            f'<programme start="{start.strftime("%Y%m%d%H%M%S")} +0000" '
            f'stop="{stop.strftime("%Y%m%d%H%M%S")} +0000" '
            f'channel={escaped_channel_id}>'
            f'<title lang="en">{escaped_title}</title>'
            '</programme>'
        )

    return programmes


def has_future_programme(programmes, channel_id, now):
    if now.tzinfo is None:
        raise ValueError('The current time must include a timezone')

    channel_attribute = f'channel={quoteattr(channel_id)}'
    for programme in programmes:
        if channel_attribute not in programme:
            continue

        for match in _XMLTV_TIME_ATTRIBUTE.finditer(programme):
            if not match.group('prefix').startswith('stop='):
                continue
            timestamp = _XMLTV_TIMESTAMP.fullmatch(match.group('timestamp'))
            if not timestamp:
                raise ValueError(
                    f'Unsupported XMLTV stop timestamp: {match.group("timestamp")}'
                )

            stop = datetime.strptime(
                timestamp.group('datetime')
                + (timestamp.group('timezone') or ' +0000'),
                '%Y%m%d%H%M%S %z',
            )
            if stop > now.astimezone(timezone.utc):
                return True

    return False
