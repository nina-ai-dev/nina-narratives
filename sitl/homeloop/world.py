"""The semantic world, as the loop drives it: sitl/semworld-step (metis-worlds' Go world, the one nina-live runs) as
a subprocess, one event in, one reply out. The world never reads a clock: every event carries its time."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def stepper():
    return os.environ.get('SEMWORLD_STEP') or str(HERE.parent / 'semworld-step/semworld-step')


class World:
    def __init__(self, members, world_map=None):
        """`members`: {name: its domain.yaml}; `world_map`: a home.map.json (none: a world with nothing in it but
        what is discovered)."""
        if world_map is None:
            f = tempfile.NamedTemporaryFile('w', suffix='.map.json', delete=False)
            f.write('{}')
            f.close()
            world_map = f.name
        cmd = [stepper(), '-receipts', '-map', str(world_map)]
        for name, manifest in members.items():
            cmd += ['-member', '%s=%s' % (name, manifest)]
        if not Path(cmd[0]).is_file():
            raise SystemExit('%s is not built (cd sitl/semworld-step && go build)' % cmd[0])
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.seq, self.hash = 0, None

    def apply(self, event):
        """The reply to one event: {seq, out, state?}. A refused event raises."""
        self.p.stdin.write(json.dumps(event) + '\n')
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError('the world stopped')
        r = json.loads(line)
        self.seq, self.hash = r['seq'], r['hash']
        if not r['ok']:
            raise RuntimeError('the world refused %s: %s' % (event.get('kind'), r.get('error')))
        return r

    def close(self):
        if self.p.poll() is None:
            self.p.stdin.close()
            self.p.wait(timeout=5)
