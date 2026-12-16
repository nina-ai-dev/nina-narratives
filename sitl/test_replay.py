import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml


class ReplayTest(unittest.TestCase):
    def test_every_row_and_finding(self):
        root = Path(__file__).resolve().parents[1]
        cli = root / 'sitl/run.sh'
        fixture = root / 'workspaces/home/scenarios/cognition/b01-completed.yaml'
        with tempfile.TemporaryDirectory() as tmp:
            # A run that violates its expectation, made here: b01-completed (its own monitor met since 7d09110's
            # completion repair) with a monitor that forbids what its rules do, attention withdrawing the finished
            # call. No repair of the rules takes this finding away; the replay must find it again.
            sc = yaml.safe_load(fixture.read_text())
            for k in ('workspace', 'metis_workspace', 'metis_home', 'world_map'):
                sc[k] = str((fixture.parent / sc[k]).resolve())
            sc['monitors'].append({'id': 'withdrawn-call', 'scene': 'B01-C08-S02', 'member': 'attention',
                                   'words': 'the finished call is withdrawn', 'forbid': {'rule': 'withdraw', 'arg': 'call'}})
            sc['expect'].append({'monitor': 'withdrawn-call', 'absent': True})
            scenario = Path(tmp) / 'b01-completed.yaml'
            scenario.write_text(yaml.safe_dump(sc))
            run = subprocess.run([cli, scenario, '--out', tmp], capture_output=True, text=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            log = Path(tmp) / json.loads(run.stdout)['run'] / 'events.jsonl'
            good = subprocess.run([cli, '--replay', log], capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertEqual([f['monitor'] for f in json.loads(good.stdout)['findings']], ['withdrawn-call'])
            rows = log.read_text().splitlines()
            rows[-1] = json.dumps(dict(findings=[], world_hash='changed'))
            log.write_text('\n'.join(rows) + '\n')
            bad = subprocess.run([cli, '--replay', log], capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn('diverged at row', bad.stderr)
