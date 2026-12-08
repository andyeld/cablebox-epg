import json
import urllib.request
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape, quoteattr


REUTERS_XUMO_CHANNEL_ID = 99951197
REUTERS_GUIDE_ID = 'ReutersNow.us'
REUTERS_GUIDE_TITLE = 'Reuters Now'
XUMO_API_URL = 'https://valencia-app-mds.xumo.com/v2/epg/10006'
XUMO_DAYS = 7
XUMO_PAGES_PER_DAY = 4


def _parse_xumo_timestamp(value, field_name):
    if not isinstance(value, str):
        raise ValueError(f'Xumo programme is missing a valid {field_name} timestamp')
    try:
        parsed = datetime.strptime(value, '%Y-%m-%dT%H:%M:%S%z')
    except ValueError as exc:
        raise ValueError(f'Invalid Xumo {field_name} timestamp: {value!r}') from exc
    return parsed.astimezone(timezone.utc)


def _programme_to_xml(schedule_item, asset, guide_id):
    start = _parse_xumo_timestamp(schedule_item.get('start'), 'start')
    stop = _parse_xumo_timestamp(schedule_item.get('end'), 'end')
    if stop <= start:
        raise ValueError('Xumo programme stop time must be after its start time')

    title = asset.get('title')
    if not isinstance(title, str) or not title.strip():
        raise ValueError('Xumo programme asset is missing a title')

    descriptions = asset.get('descriptions', {})
    description = ''
    if isinstance(descriptions, dict):
        description = descriptions.get('medium') or descriptions.get('small') or ''
    if description and not isinstance(description, str):
        raise ValueError('Xumo programme description must be text')

    programme_xml = (
        f'<programme start="{start.strftime("%Y%m%d%H%M%S")} +0000" '
        f'stop="{stop.strftime("%Y%m%d%H%M%S")} +0000" '
        f'channel={quoteattr(guide_id)}>'
        f'<title lang="en">{escape(title)}</title>'
    )
    if description:
        programme_xml += f'<desc lang="en">{escape(description)}</desc>'
    return start, programme_xml + '</programme>'


def parse_xumo_pages(pages, channel_id=REUTERS_XUMO_CHANNEL_ID, guide_id=REUTERS_GUIDE_ID):
    programmes = {}

    for page_number, payload in enumerate(pages):
        if not isinstance(payload, dict):
            raise ValueError(f'Xumo page {page_number} is not a JSON object')

        channels = payload.get('channels')
        assets = payload.get('assets')
        if not isinstance(channels, list) or not isinstance(assets, dict):
            raise ValueError(f'Xumo page {page_number} is missing channels or assets')

        channel = next(
            (item for item in channels if item.get('channelId') == channel_id),
            None,
        )
        if channel is None:
            raise ValueError(f'Xumo page {page_number} does not contain Reuters Now')

        schedule = channel.get('schedule')
        if not isinstance(schedule, list):
            raise ValueError(f'Xumo Reuters schedule on page {page_number} is invalid')

        for schedule_item in schedule:
            if not isinstance(schedule_item, dict):
                raise ValueError(f'Xumo schedule item on page {page_number} is invalid')
            asset_id = schedule_item.get('assetId')
            if not isinstance(asset_id, str) or not asset_id:
                raise ValueError(f'Xumo schedule item on page {page_number} has no asset ID')

            key = (
                schedule_item.get('start'),
                schedule_item.get('end'),
                asset_id,
            )
            if key in programmes:
                continue

            asset = assets.get(asset_id)
            if not isinstance(asset, dict):
                raise ValueError(f'Xumo page {page_number} is missing asset {asset_id}')

            start, programme_xml = _programme_to_xml(schedule_item, asset, guide_id)
            programmes[key] = (start, programme_xml)

    return [
        programme_xml
        for _, programme_xml in sorted(programmes.values(), key=lambda item: item[0])
    ]


def fetch_reuters_programmes(now=None):
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError('The current time must include a timezone')

    today = now.astimezone(timezone.utc).date()
    headers = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}
    pages = []

    for day_offset in range(XUMO_DAYS):
        guide_date = today + timedelta(days=day_offset)
        for page_number in range(XUMO_PAGES_PER_DAY):
            url = (
                f'{XUMO_API_URL}/{guide_date:%Y%m%d}/{page_number}.json'
                '?f=asset.title&f=asset.descriptions&limit=50&offset=0'
            )
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=30) as response:
                pages.append(json.load(response))

    programmes = parse_xumo_pages(pages)
    if not programmes:
        raise RuntimeError('Xumo returned no Reuters Now programme listings')
    return programmes
