import unittest

from epg_time import adjust_programme_times


class AdjustProgrammeTimesTests(unittest.TestCase):
    def test_shifts_wfts_start_and_stop_across_midnight(self):
        programme = (
            '<programme start="20261208091500 +0000" '
            'stop="20261208121500 +0000" channel="468990">'
            '<title>Live: NFL Football</title></programme>'
        )

        adjusted = adjust_programme_times(programme, '468990')

        self.assertIn('start="20261207201500 +0000"', adjusted)
        self.assertIn('stop="20261207231500 +0000"', adjusted)

    def test_leaves_other_channels_unchanged(self):
        programme = '<programme start="20261208091500 +0000" channel="other"></programme>'

        self.assertEqual(adjust_programme_times(programme, 'other'), programme)

    def test_rejects_unrecognized_wfts_timestamps(self):
        programme = '<programme start="not-a-time" channel="468990"></programme>'

        with self.assertRaises(ValueError):
            adjust_programme_times(programme, '468990')


if __name__ == '__main__':
    unittest.main()
