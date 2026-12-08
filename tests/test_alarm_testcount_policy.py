import json
import unittest

from services.alarm_builder import build_slot_alarm
from services.machine_slot_export import slot_metrics


class AlarmTestCountPolicyTests(unittest.TestCase):
    def setUp(self):
        self.config = dict(
            continuous_fail_count=3,
            target_15=100,
            target_30=100,
        )

    @staticmethod
    def row(i, result='PASS', scrap=None, test_count=1):
        return dict(
            id=i, DATE='20261207', TIME=f'00:00:{i:02d}', MODEL='ABCDE',
            LOTNO='LOT1', RESULT=result, SCRAPCODE=scrap,
            TEST_COUNT=test_count, SERIAL=f'SN{i}', QTY=1,
        )

    def test_same_scrap_alarm_counts_only_test_count_zero_but_yield_uses_all(self):
        # Newest first: the three TEST_COUNT=0 FAIL rows form the same-scrap run.
        rows = [self.row(15, 'PASS', test_count=1)]
        rows += [self.row(14, 'FAIL', 'A', 2), self.row(13, 'FAIL', 'A', 0),
                 self.row(12, 'PASS', test_count=3), self.row(11, 'FAIL', 'A', 0),
                 self.row(10, 'FAIL', 'A', 2), self.row(9, 'FAIL', 'A', 0)]
        rows += [self.row(i, 'PASS', test_count=2) for i in range(8, 0, -1)]
        alarm = build_slot_alarm(rows, '20261207', self.config)
        self.assertIsNotNone(alarm)
        evidence = json.loads(alarm['evidence_json'])
        self.assertEqual([r['TEST_COUNT'] for r in evidence['1'][0]['tests']], [0, 0, 0])
        # Yield's 15-test evidence retains retests: it is not filtered to TEST_COUNT=0.
        self.assertEqual(len(evidence['15']['tests']), 15)
        self.assertTrue(any(r['TEST_COUNT'] != 0 for r in evidence['15']['tests']))

    def test_different_scrap_sequence_does_not_create_an_alarm(self):
        rows = [self.row(3, 'FAIL', 'A', 0), self.row(2, 'FAIL', 'B', 0),
                self.row(1, 'FAIL', 'C', 0)]
        alarm = build_slot_alarm(rows, '20261207', dict(
            continuous_fail_count=3, target_15=0, target_30=0))
        self.assertIsNone(alarm)

    def test_export_same_scrap_metric_filters_test_count_zero(self):
        rows = [self.row(3, 'FAIL', 'A', 0), self.row(2, 'FAIL', 'A', 2),
                self.row(1, 'FAIL', 'A', 0)]
        _, _, same = slot_metrics(rows, dict(continuous_fail_count=3))
        self.assertFalse(same)
        rows.insert(1, self.row(4, 'FAIL', 'A', 0))
        _, _, same = slot_metrics(rows, dict(continuous_fail_count=3))
        self.assertTrue(same)


if __name__ == '__main__':
    unittest.main()
