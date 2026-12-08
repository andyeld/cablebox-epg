import unittest
from xml.etree import ElementTree

from xumo_epg import REUTERS_GUIDE_ID, parse_xumo_pages


def make_page(schedule, assets):
    return {
        'channels': [
            {
                'channelId': 99951197,
                'schedule': schedule,
            }
        ],
        'assets': assets,
    }


class ParseXumoPagesTests(unittest.TestCase):
    def test_converts_schedule_to_xmltv_utc_and_escapes_text(self):
        page = make_page(
            [
                {
                    'assetId': 'reuters-morning',
                    'start': '2026-12-08T12:00:00+0000',
                    'end': '2026-12-08T15:00:00+0100',
                }
            ],
            {
                'reuters-morning': {
                    'title': 'Reuters & Morning News',
                    'descriptions': {'medium': 'News & analysis'},
                }
            },
        )

        programmes = parse_xumo_pages([page])

        self.assertEqual(len(programmes), 1)
        programme = ElementTree.fromstring(programmes[0])
        self.assertEqual(programme.get('start'), '20261208120000 +0000')
        self.assertEqual(programme.get('stop'), '20261208140000 +0000')
        self.assertEqual(programme.get('channel'), REUTERS_GUIDE_ID)
        self.assertEqual(programme.findtext('title'), 'Reuters & Morning News')
        self.assertEqual(programme.findtext('desc'), 'News & analysis')

    def test_deduplicates_programmes_repeated_on_overlapping_pages(self):
        item = {
            'assetId': 'reuters-morning',
            'start': '2026-12-08T12:00:00+0000',
            'end': '2026-12-08T14:00:00+0000',
        }
        page = make_page(
            [item],
            {'reuters-morning': {'title': 'Reuters Morning News'}},
        )

        programmes = parse_xumo_pages([page, page])

        self.assertEqual(len(programmes), 1)

    def test_rejects_schedule_entry_without_an_asset(self):
        page = make_page(
            [
                {
                    'assetId': 'missing',
                    'start': '2026-12-08T12:00:00+0000',
                    'end': '2026-12-08T14:00:00+0000',
                }
            ],
            {},
        )

        with self.assertRaisesRegex(ValueError, 'missing asset'):
            parse_xumo_pages([page])


if __name__ == '__main__':
    unittest.main()
