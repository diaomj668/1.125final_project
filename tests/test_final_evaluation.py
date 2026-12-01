"""Aggregation integrity tests; fixtures are synthetic and never evaluation data."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.final_evaluation import summarize, collect_frozen


class PacingReviewTests(unittest.TestCase):
    def fixture(self, root):
        run, judge = root/'benchmark', root/'ai_review'
        run.mkdir(); judge.mkdir()
        mapping = {'01':{'A':'planner','B':'baseline'}, '02':{'A':'baseline','B':'planner'}}
        (run/'review_key_private.json').write_text(json.dumps(mapping))
        (run/'summary.json').write_text(json.dumps({'cases':[
            {'planner_check':{'passes':True},'baseline':{'passes':i==0}} for i in range(2)]}))
        inputs=[]
        for case, scores in [('01', {'A':(5,3),'B':(4,4)}), ('02', {'A':(3,5),'B':(4,2)})]:
            p=run/case; p.mkdir()
            metric=dict(stops=2,travel_min=10,waiting_min=20,visit_min=120)
            (p/'pacing_metrics.json').write_text(json.dumps({'original':metric,'revised':metric}))
            p=judge/case; p.mkdir()
            (p/'input.json').write_text('{}')
            digest=hashlib.sha256(b'{}').hexdigest(); inputs.append(dict(case=case,sha256=digest))
            rating={label:dict(feasibility=f,usefulness=u,evidence='Synthetic fixture',uncertainty='Test only')
                for label,(f,u) in scores.items()}
            rating.update(preferred_usefulness='A',comparison='Synthetic fixture')
            (p/'rating.json').write_text(json.dumps(rating))
            (p/'response.json').write_text(json.dumps({'input_sha256':digest,
                'response':{'usage':{'input_tokens':10,'output_tokens':3},
                    'content':[{'type':'text','text':json.dumps(rating)}]}}))
        (judge/'manifest.json').write_text(json.dumps({'inputs':inputs}))

    def test_system_mapping_totals_means_and_missing_pairs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); self.fixture(root)
            with contextlib.redirect_stdout(io.StringIO()): summarize(SimpleNamespace(out=root,report_path=root/"REPORT.md"))
            s=json.loads((root/'summary.json').read_text())
            self.assertEqual(s['completed_pairs'],2)
            self.assertEqual(s['expected_pairs'],20)
            self.assertEqual(s['missing_pairs'],18)
            self.assertIn('PARTIAL RUN',(root/'REPORT.md').read_text())
            self.assertEqual(s['means']['planner'],{'feasibility':4.5,'usefulness':2.5})
            self.assertEqual(s['means']['baseline'],{'feasibility':3.5,'usefulness':4.5})
            self.assertEqual(s['preferred_usefulness'],{'planner':1,'baseline':1,'tie':0})
            self.assertEqual(s['usage'],{'input_tokens':20,'output_tokens':6})
            self.assertEqual(s['human_completed_pairs'],0)

    def test_changed_judge_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); self.fixture(root)
            (root/'ai_review/01/input.json').write_text('{"changed":true}')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                summarize(SimpleNamespace(out=root,report_path=root/"REPORT.md"))

    def test_changed_score_is_rejected_against_original_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); self.fixture(root)
            path=root/'ai_review/01/rating.json'
            rating=json.loads(path.read_text()); rating['A']['usefulness']=5
            path.write_text(json.dumps(rating))
            with self.assertRaisesRegex(ValueError,'scores differ'):
                summarize(SimpleNamespace(out=root,report_path=root/"REPORT.md"))


class BoundedCollectionTests(unittest.TestCase):
    def fixture(self,root):
        judge=root/'ai_review';judge.mkdir()
        inputs=[]
        for case in ['01','02','03']:
            p=judge/case;p.mkdir();(p/'input.json').write_text('{}')
            inputs.append(dict(case=case,sha256=hashlib.sha256(b'{}').hexdigest()))
        (judge/'manifest.json').write_text(json.dumps({'inputs':inputs}))

    def test_parallel_workers_respect_limit_and_do_not_duplicate_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root);calls=[]
            def fake_collect(out,limit):
                folders=list(out.glob('[0-9][0-9]'))
                self.assertEqual(len(folders),1);self.assertEqual(limit,1)
                calls.append(folders[0].name)
                (folders[0]/'response.json').write_text('{}')
                (folders[0]/'rating.json').write_text('{}')
            with patch('scripts.final_evaluation.ai_review.collect',side_effect=fake_collect),contextlib.redirect_stdout(io.StringIO()):
                collect_frozen(SimpleNamespace(out=root,limit=2,workers=2))
            self.assertEqual(sorted(calls),['01','02'])
            self.assertFalse((root/'ai_review/03/response.json').exists())
            self.assertEqual(list(root.glob('ai_review/*/.collect.lock')),[])

    def test_tampered_input_sends_no_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/'ai_review/03/input.json').write_text('{"tampered":true}')
            with patch('scripts.final_evaluation.ai_review.collect') as api,self.assertRaisesRegex(ValueError,'no requests sent'):
                collect_frozen(SimpleNamespace(out=root,limit=2,workers=2))
            api.assert_not_called()

    def test_existing_unparsed_response_is_not_rejudged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root);calls=[]
            old=root/'ai_review/01/response.json';old.write_text('{"original":"retained"}')
            def fake_collect(out,limit):
                p=list(out.glob('[0-9][0-9]'))[0];calls.append(p.name)
                (p/'response.json').write_text('{}');(p/'rating.json').write_text('{}')
            with patch('scripts.final_evaluation.ai_review.collect',side_effect=fake_collect),contextlib.redirect_stdout(io.StringIO()):
                collect_frozen(SimpleNamespace(out=root,limit=1,workers=2))
            self.assertEqual(calls,['02'])
            self.assertEqual(old.read_text(),'{"original":"retained"}')
            self.assertFalse((root/'ai_review/01/rating.json').exists())

    def test_first_api_failure_stops_queued_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root);calls=[]
            def fail(out,limit):
                calls.append(list(out.glob('[0-9][0-9]'))[0].name)
                raise RuntimeError('Synthetic API rejection')
            with patch('scripts.final_evaluation.ai_review.collect',side_effect=fail),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit):
                collect_frozen(SimpleNamespace(out=root,limit=3,workers=1))
            self.assertEqual(calls,['01'])


if __name__=='__main__':
    unittest.main()
