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

from scripts.final_evaluation import summarize, collect_frozen, systems_for_case
from scripts import compare


class FinalEvaluationTests(unittest.TestCase):
    def fixture(self, root):
        run, judge = root/'benchmark', root/'ai_review'
        run.mkdir(); judge.mkdir()
        mapping = {'01':{'A':'planner','B':'baseline'}, '02':{'A':'baseline','B':'planner'}}
        (run/'summary.json').write_text(json.dumps({'cases':[
            {'planner_check':{'passes':True},'baseline':{'passes':i==0}} for i in range(2)]}))
        inputs=[]
        for case, scores in [('01', {'A':(5,3),'B':(4,4)}), ('02', {'A':(3,5),'B':(4,2)})]:
            p=run/case; p.mkdir()
            planner={'stops':[{'name':'Planner fixture '+case,'start':'10:00','end':'11:00','cost':15}]}
            baseline={'stops':[{'name':'Baseline fixture '+case,'start':'10:00','end':'11:00','cost':12}]}
            (p/'planner.json').write_text(json.dumps(planner))
            (p/'baseline.json').write_text(json.dumps({'text':json.dumps(baseline)}))
            named={'planner':compare.display(planner),'baseline':compare.display(baseline)}
            packet='# Case '+case+'\n\nSynthetic request\n\n'
            for label in ('A','B'):
                packet+='## '+label+'\n\n'+named[mapping[case][label]]+'\n\n'
            packet+='Historical catalog evidence (synthetic fixture):\n[]'
            p=judge/case; p.mkdir()
            (p/'input.json').write_text(json.dumps({'messages':[{'role':'user','content':packet}]}))
            digest=hashlib.sha256((p/'input.json').read_bytes()).hexdigest(); inputs.append(dict(case=case,sha256=digest))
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

    def test_private_review_key_cannot_change_public_score_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/'benchmark/review_key_private.json').write_text('Invalid and deliberately unused')
            with contextlib.redirect_stdout(io.StringIO()):
                summarize(SimpleNamespace(out=root,report_path=root/'REPORT.md'))
            self.assertEqual(json.loads((root/'summary.json').read_text())['means']['planner']['feasibility'],4.5)

    def test_changed_named_itinerary_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/'benchmark/01/planner.json').write_text(json.dumps({'stops':[]}))
            with self.assertRaisesRegex(ValueError,'exact public output match'):
                summarize(SimpleNamespace(out=root,report_path=root/'REPORT.md'))

    def test_identical_outputs_are_rejected_as_ambiguous(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root);case=root/'benchmark/01'
            planner=json.loads((case/'planner.json').read_text())
            (case/'baseline.json').write_text(json.dumps({'text':json.dumps(planner)}))
            packet={'messages':[{'content':'# Case\n\n## A\n\n'+compare.display(planner)+'\n\n## B\n\n'+compare.display(planner)}]}
            with self.assertRaisesRegex(ValueError,'found 2'):
                systems_for_case(case,packet)

    def test_missing_variant_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            with self.assertRaisesRegex(ValueError,'exactly one A and one B'):
                systems_for_case(root/'benchmark/01',{'messages':[{'content':'## A\n\nOnly one option'}]})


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
