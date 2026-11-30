import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from planner.cli import main as cli_main
from scripts.configure_google_key import configure


class ConfigurationTests(unittest.TestCase):
    def test_google_key_update_preserves_project_data_and_other_keys_without_claude(self):
        settings={'Config':{'Labels':{'com.docker.compose.project':'existing-demo'},'Env':['GOOGLE_MAPS_API_KEY=existing-routes','ANTHROPIC_API_KEY=']},'Mounts':[{'Destination':'/app/data/raw','Source':'/external/dataset'}]}
        for variable in ('GOOGLE_MAPS_API_KEY','GOOGLE_MAPS_BROWSER_KEY'):
            with self.subTest(variable=variable), TemporaryDirectory() as folder:
                root=Path(folder);(root/'compose.yaml').touch()
                with patch('scripts.configure_google_key.getpass.getpass',return_value='new-test-key'), patch('scripts.configure_google_key.subprocess.run',side_effect=[SimpleNamespace(stdout='container\n'),SimpleNamespace(stdout=json.dumps([settings])),SimpleNamespace(returncode=0)]) as run,contextlib.redirect_stdout(io.StringIO()):
                    configure(variable,'prompt',root)
                call=run.call_args_list[-1]
                self.assertEqual(call.args[0],['docker','compose','-p','existing-demo','up','-d','--build','--no-deps','planner'])
                self.assertEqual(call.kwargs['env']['PLANNER_DATA_DIR'],'/external/dataset')
                self.assertEqual(call.kwargs['env'][variable],'new-test-key')
                if variable=='GOOGLE_MAPS_BROWSER_KEY':self.assertEqual(call.kwargs['env']['GOOGLE_MAPS_API_KEY'],'existing-routes')

    def test_unknown_existing_mount_does_not_recreate_container(self):
        settings={'Config':{'Labels':{},'Env':[]},'Mounts':[]}
        with TemporaryDirectory() as folder:
            root=Path(folder);(root/'compose.yaml').touch()
            with patch('scripts.configure_google_key.getpass.getpass',return_value='test'),patch('scripts.configure_google_key.subprocess.run',side_effect=[SimpleNamespace(stdout='container\n'),SimpleNamespace(stdout=json.dumps([settings]))]) as run,self.assertRaises(SystemExit):configure('GOOGLE_MAPS_API_KEY','prompt',root)
            self.assertEqual(run.call_count,2)

    def test_invalid_cli_inputs_rejected_before_loading_or_network(self):
        invalid=[['--budget','nan'],['--budget','-1'],['--radius-km','inf'],['--radius-km','0'],['--start','25:00'],['--end','12:99'],['--start','18:00','--end','10:00'],['--anchor','nan,0'],['--anchor','100,0'],['--max-stops','0'],['--interests','']]
        for args in invalid:
            with self.subTest(args=args),patch('planner.cli.load_businesses') as load,contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as caught:cli_main(args)
            self.assertEqual(caught.exception.code,2);load.assert_not_called()
