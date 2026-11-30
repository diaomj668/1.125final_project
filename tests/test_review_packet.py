import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile
from scripts.export_review import main


class ReviewPacketTests(unittest.TestCase):
    def test_html_includes_full_constraints_and_shared_evidence_without_identity(self):
        with TemporaryDirectory() as folder:
            run=Path(folder)/'grounded';review=run/'review';review.mkdir(parents=True);case=run/'01';case.mkdir()
            (review/'01.md').write_text('# Case 01\n\nTrip. Food visits last 60 min. Breakfast 07:00–10:30.\nReturn JSON only, not reviewer instructions.\n\n## A\n\nAnonymous option one\n\n## B\n\nAnonymous option two\n')
            (review/'scores.csv').write_text('case,variant,reviewer,feasibility,usefulness,evidence,minutes_spent\n01,A,,,,,\n01,B,,,,,\n')
            (case/'catalog.json').write_text(json.dumps([{'name':'Venue <test>','hours':'9AM–5PM'}]))
            (run/'review_key_private.json').write_text('SECRET IDENTITY TEST')
            dest=Path(folder)/'exports'
            with patch('sys.argv',['export_review','--run',str(run),'--out',str(dest)]),contextlib.redirect_stdout(io.StringIO()):main()
            html=(review/'index.html').read_text()
            self.assertIn('Food visits last 60 min',html);self.assertIn('Breakfast 07:00–10:30',html)
            self.assertIn('Venue &lt;test&gt;',html);self.assertIn('9AM–5PM',html)
            self.assertNotIn('Return JSON only',html);self.assertNotIn('SECRET IDENTITY TEST',html)
            with zipfile.ZipFile(dest/'review-grounded.zip') as z:self.assertFalse(any('private' in x for x in z.namelist()))
