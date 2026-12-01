"""Local tunnel deployment must preserve the primary Cloud Run evidence."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.deploy_local import main


class LocalDeploymentTests(unittest.TestCase):
    def test_local_launch_preserves_cloud_receipt_and_primary_readme_url(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);data=root/'data/raw';data.mkdir(parents=True)
            (data/'meta-Massachusetts.json.gz').touch()
            evidence=root/'evaluation';evidence.mkdir()
            cloud=evidence/'deployment.json'
            original=b'{"platform":"Google Cloud Run","revision":"keep-this-revision"}\n'
            cloud.write_bytes(original)
            readme='Primary: https://existing.run.app/\n'
            (root/'README.md').write_text(readme)
            response=unittest.mock.MagicMock()
            response.__enter__.return_value.read.return_value=b'recoveryReport Meals to include'
            with patch('scripts.deploy_local.ROOT',root), \
                 patch('sys.argv',['deploy_local','--data',str(data)]), \
                 patch('scripts.deploy_local.subprocess.run',side_effect=[SimpleNamespace(returncode=0),SimpleNamespace(stdout='https://fixture.trycloudflare.com',stderr='')]), \
                 patch('scripts.deploy_local.urllib.request.urlopen',return_value=response), \
                 contextlib.redirect_stdout(io.StringIO()):
                main()
            self.assertEqual(cloud.read_bytes(),original)
            self.assertEqual((root/'README.md').read_text(),readme)
            local=json.loads((evidence/'local_deployment.json').read_text())
            self.assertTrue(local['temporary_url'])
            self.assertEqual(local['public_url'],'https://fixture.trycloudflare.com')
