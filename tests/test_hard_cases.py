import json
import unittest
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / 'evaluation' / 'hard_cases.json'


class HardCaseResultsTests(unittest.TestCase):
    """Checks the saved real-catalog results; the dataset itself is not needed here."""

    def setUp(self):
        self.data = json.loads(RESULTS.read_text(encoding='utf-8'))

    def test_all_saved_cases_pass(self):
        self.assertEqual(self.data['passed'], self.data['total'])
        self.assertEqual(self.data['total'], len(self.data['cases']))

    def test_closure_replan_is_a_real_rebuild(self):
        case = next(c for c in self.data['cases'] if c['case'] == 'real_closure_replan')
        self.assertEqual(case['actual'], 'replanned')
        self.assertIn(case['closed_place'], [s['name'] for s in case['original']])
        self.assertNotIn(case['closed_place'], [s['name'] for s in case['revised_suffix']])
        self.assertTrue(any(f['rule'] == 'unavailable' for f in case['checker_findings_before_rebuild']))

    def test_rejections_return_no_plan(self):
        for name in ('impossible_budget', 'breakfast_after_window'):
            case = next(c for c in self.data['cases'] if c['case'] == name)
            self.assertEqual(case['actual'], 'no_checked_plan')


if __name__ == '__main__':
    unittest.main()
