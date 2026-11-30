"""Benchmark status handling without any live model calls or made-up ratings."""
from dataclasses import replace
import unittest
from planner.demo import businesses
from planner.planner import Request
from planner.agent import plan_with_checks
from scripts.compare import baseline_check, stops_json
import json


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.bs = businesses()
        self.catalog = {b.gmap_id:b for b in self.bs}
        self.req = Request('Saturday', ('culture',), 80)
        self.stops = stops_json(plan_with_checks(self.bs, self.catalog, self.req).itinerary)

    def check(self, stops):
        return baseline_check({'text': json.dumps({'stops':stops})}, self.req, self.catalog)

    def test_valid_output_checked_against_historical_catalog(self):
        self.assertTrue(self.check(self.stops)['passes'])

    def test_unmatched_records_are_unverified_not_silently_discarded(self):
        self.stops[0] = dict(self.stops[0], dataset_id=None, name='Unverified venue')
        result = self.check(self.stops)
        self.assertEqual(result['status'], 'unmatched_records')
        self.assertFalse(result['passes'])

    def test_mismatched_name_with_valid_id_is_not_passed(self):
        self.stops[0] = dict(self.stops[0], name='Wrong claimed name')
        self.assertFalse(self.check(self.stops)['passes'])

    def test_time_and_budget_violations_detected(self):
        self.stops[0] = dict(self.stops[0], start='00:00', end='01:30', cost=1000)
        rules = {v['rule'] for v in self.check(self.stops)['violations']}
        self.assertTrue({'open_hours', 'within_day', 'cost'} <= rules)
        result = baseline_check({'text': json.dumps({'stops': self.stops})}, replace(self.req, budget=0), self.catalog)
        self.assertIn('budget', {v['rule'] for v in result['violations']})

    def test_internal_url_policy_is_separate_from_disclosed_constraints(self):
        self.stops[0] = dict(self.stops[0], url=self.stops[0]['url']+'?example=1')
        result = self.check(self.stops)
        self.assertFalse(result['passes'])
        self.assertTrue(result['disclosed_constraints_pass'])

    def test_no_plan_parse_and_api_errors_are_distinct(self):
        self.assertEqual(self.check([])['status'], 'no_plan')
        self.assertEqual(baseline_check({'text':'bad JSON'}, self.req, self.catalog)['status'], 'parse_error')
        self.assertEqual(baseline_check({'status':'api_error'}, self.req, self.catalog)['status'], 'api_error')


class ReviewExportTests(unittest.TestCase):
    def test_blind_export_empty_scores_and_only_complete_pairs_are_summarized(self):
        import csv
        from dataclasses import asdict
        import hashlib
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        from unittest.mock import patch
        from scripts.compare import dump, review, summarize
        bs = businesses()
        req = Request('Saturday', ('culture',), 80)
        payload = dict(status='planned', stops=stops_json(plan_with_checks(bs, {b.gmap_id:b for b in bs}, req).itinerary))
        with TemporaryDirectory() as temp:
            root=Path(temp); data=root/'data'; data.mkdir()
            (data/'meta-Massachusetts.json.gz').write_bytes(b'unit-test-only')
            out=root/'run'; out.mkdir(); case=out/'01'; case.mkdir()
            dump(out/'manifest.json', dict(track='plain', data_sha256=hashlib.sha256(b'unit-test-only').hexdigest()))
            dump(case/'request.json', asdict(req)); dump(case/'planner.json', payload)
            dump(case/'baseline.json', dict(text=json.dumps(payload)))
            (case/'prompt.txt').write_text('Unit test request')
            args=SimpleNamespace(out=out, data=str(data))
            review(args)
            score=out/'review/scores.csv'
            with score.open() as f: rows=list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(not row['feasibility'] and not row['usefulness'] for row in rows))
            rows[0].update(reviewer='unit-test-reviewer', feasibility='4', usefulness='3')
            def write():
                with score.open('w',newline='') as f:
                    writer=csv.DictWriter(f,fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
            write()
            with patch('scripts.compare.load_businesses', return_value=(bs,{})): summarize(args)
            partial=json.loads((out/'summary.json').read_text())
            self.assertEqual(partial['completed_human_pairs'],0)
            self.assertEqual(partial['incomplete_human_pairs'],1)
            self.assertIsNone(partial['human']['planner']['mean_feasibility'])
            rows[1].update(reviewer='unit-test-reviewer',feasibility='5',usefulness='4'); write()
            with patch('scripts.compare.load_businesses', return_value=(bs,{})): summarize(args)
            complete=json.loads((out/'summary.json').read_text())
            self.assertEqual(complete['completed_human_pairs'],1)
            self.assertEqual(complete['human']['planner']['ratings'],1)
            self.assertEqual(complete['human']['baseline']['ratings'],1)


if __name__ == '__main__': unittest.main()
