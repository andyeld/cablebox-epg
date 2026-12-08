import re
from datetime import datetime, timedelta


WFTS_XMLTV_ID = '468990'
WFTS_TIME_SHIFT_HOURS = 13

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

        shifted = datetime.strptime(parsed.group('datetime'), '%Y%m%d%H%M%S')
        shifted -= timedelta(hours=WFTS_TIME_SHIFT_HOURS)
        return (
            match.group('prefix')
            + shifted.strftime('%Y%m%d%H%M%S')
            + (parsed.group('timezone') or '')
            + '"'
        )

    adjusted, count = _XMLTV_TIME_ATTRIBUTE.subn(shift_timestamp, programme_xml)
    if count == 0:
        raise ValueError('WFTS programme has no XMLTV start/stop timestamp')
    return adjusted
