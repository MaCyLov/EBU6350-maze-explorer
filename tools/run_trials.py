"""macOS driver for the six pre-registered trials. Launch outside Webots."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import time
import tempfile

from evaluate import ROOT, evaluate
from check_outputs import main as preflight

WEBOTS = ROOT/'.dev/Webots.app'
if not WEBOTS.exists():
    WEBOTS = Path('/Applications/Webots.app')


def trial(condition, number, dest, maze='maze417', seed=12345, port=1248, *, diagnostic=False):
    if diagnostic and (condition or dest.name != 'diagnostic'):
        raise ValueError('Keep synthetic faults out of graded and paired runs')
    name = f'{condition}{number}'
    folder = dest / name
    folder.mkdir(parents=True, exist_ok=False)
    log = folder / 'console.log'
    env = dict(os.environ, WEBOTS_HOME=str(WEBOTS), PYTHONDONTWRITEBYTECODE='1',
               MAZE_MAP=maze, MAZE_SIGN_SEED=str(seed), CR_TRIAL=condition,
               PATH=f"{ROOT}/.venv/bin:{os.environ['PATH']}", LANG='en_US.UTF-8', LC_ALL='en_US.UTF-8')
    for key in ['PYTHONHOME', 'PYTHONPATH']:
        env.pop(key, None)
    with tempfile.TemporaryDirectory(dir=ROOT/'.dev') as tmp:
        proj = Path(tmp)/'MazeDev'
        shutil.copytree(ROOT/'MazeDev', proj, ignore=shutil.ignore_patterns('*.csv', 'debug', 'signs', '__pycache__'))
        student = proj/'controllers/maze_explorer'
        if diagnostic:
            (student/'maze_explorer.py').rename(student/'normal_controller.py')
            shutil.copy2(ROOT/'tools/drift_probe.py', student/'maze_explorer.py')
        referee = proj/'controllers/maze_supervisor'
        print('Starting', name, flush=True)
        with log.open('w') as output:
            proc = subprocess.Popen([str(WEBOTS/'Contents/MacOS/webots'), '--mode=fast','--batch',
                                     '--stdout','--stderr',f'--port={port}','--no-rendering',str(proj/'worlds/random_maze.wbt')],
                                    env=env, stdout=output, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + (240 if condition else 600)
                while proc.poll() is None and time.monotonic() < deadline:
                    time.sleep(.25)
                    text = log.read_text(errors='replace')
                    if '[stop]' in text or 'Traceback' in text:
                        break
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
            for source in [*student.glob('*.csv'), *student.glob('*.py'), *referee.glob('*.csv')]:
                shutil.copy2(source, folder/source.name)
            if (student/'signs').exists():
                shutil.copytree(student/'signs',folder/'signs')
    text = log.read_text()
    if '[stop]' not in text or f'map {maze} loaded' not in text or f'seed {seed}' not in text:
        raise RuntimeError(f'Cannot validate {log}')
    evaluate(folder)
    if not diagnostic and preflight(folder):
        raise RuntimeError(f'Invalid outputs in {folder}')


if __name__ == '__main__':
    target = ROOT/'runs'/'task_c_v5'
    for name in (sys.argv[1:] or ['on1','on2','on3','off1','off2','off3']):
        if name not in ('on1','on2','on3','off1','off2','off3'):
            raise ValueError(name)
        trial(name[:-1], int(name[-1]), target)
