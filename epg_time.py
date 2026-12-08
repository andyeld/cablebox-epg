import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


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
