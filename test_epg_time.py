import unittest
from datetime import datetime, timezone
from xml.etree import ElementTree

from epg_time import (
    adjust_programme_times,
    generate_continuous_programmes,
    has_future_programme,
)


class AdjustProgrammeTimesTests(unittest.TestCase):
    def test_converts_winter_wfts_schedule_to_utc_across_midnight(self):
        programme = (
            '<programme start="20261208091500 +0000" '
            'stop="20261208121500 +0000" channel="468990">'
            '<title>Live: NFL Football</title></programme>'
        )

        adjusted = adjust_programme_times(programme, '468990')

        self.assertIn('start="20261208011500 +0000"', adjusted)
        self.assertIn('stop="20261208041500 +0000"', adjusted)

    def test_accounts_for_daylight_saving_time(self):
        programme = (
            '<programme start="20260714091500 +0000" '
            'stop="20260714121500 +0000" channel="468990">'
            '<title>Live: NFL Football</title></programme>'
        )

        adjusted = adjust_programme_times(programme, '468990')

        self.assertIn('start="20260714001500 +0000"', adjusted)
        self.assertIn('stop="20260714031500 +0000"', adjusted)

    def test_leaves_other_channels_unchanged(self):
        programme = '<programme start="20261208091500 +0000" channel="other"></programme>'

        self.assertEqual(adjust_programme_times(programme, 'other'), programme)

    def test_rejects_unrecognized_wfts_timestamps(self):
        programme = '<programme start="not-a-time" channel="468990"></programme>'

        with self.assertRaises(ValueError):
            adjust_programme_times(programme, '468990')

    def test_generates_a_continuous_news_guide_in_utc(self):
        programmes = generate_continuous_programmes(
            'TampaBay28Plus.us',
            'Tampa Bay 28+ News',
            datetime(2026, 12, 8, 3, 41, tzinfo=timezone.utc),
            days=2,
        )

        first = ElementTree.fromstring(programmes[0])
        second = ElementTree.fromstring(programmes[1])
        self.assertEqual(len(programmes), 2)
        self.assertEqual(first.get('start'), '20261208000000 +0000')
        self.assertEqual(first.get('stop'), second.get('start'))
        self.assertEqual(first.get('channel'), 'TampaBay28Plus.us')
        self.assertEqual(first.findtext('title'), 'Tampa Bay 28+ News')

    def test_rejects_naive_time_for_continuous_guide(self):
        with self.assertRaises(ValueError):
            generate_continuous_programmes(
                'TampaBay28Plus.us',
                'Tampa Bay 28+ News',
                datetime(2026, 12, 8),
            )

    def test_detects_future_coverage_for_the_requested_channel(self):
        programme = (
            '<programme start="20261209000000 +0000" '
            'stop="20261210000000 +0000" channel="CNA">'
            '<title>CNA News</title></programme>'
        )

        self.assertTrue(
            has_future_programme(
                [programme],
                'CNA',
                datetime(2026, 12, 9, 5, tzinfo=timezone.utc),
            )
        )
        self.assertFalse(
            has_future_programme(
                [programme],
                'Other',
                datetime(2026, 12, 9, 5, tzinfo=timezone.utc),
            )
        )

    def test_detects_expired_schedule_as_missing_future_coverage(self):
        programme = (
            '<programme start="20261208000000 +0000" '
            'stop="20261209000000 +0000" channel="CNA">'
            '<title>CNA News</title></programme>'
        )

        self.assertFalse(
            has_future_programme(
                [programme],
                'CNA',
                datetime(2026, 12, 9, 5, tzinfo=timezone.utc),
            )
        )


if __name__ == '__main__':
    unittest.main()
