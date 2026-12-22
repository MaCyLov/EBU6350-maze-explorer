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


def trial(condition, number, dest):
    name = f'{condition}{number}'
    folder = dest / name
    folder.mkdir(parents=True, exist_ok=False)
    log = folder / 'console.log'
    env = dict(os.environ, WEBOTS_HOME=str(WEBOTS), PYTHONDONTWRITEBYTECODE='1',
               MAZE_MAP='maze417', MAZE_SIGN_SEED='12345', CR_TRIAL=condition,
               PATH=f"{ROOT}/.venv/bin:{os.environ['PATH']}", LANG='en_US.UTF-8', LC_ALL='en_US.UTF-8')
    for key in ['PYTHONHOME', 'PYTHONPATH']:
        env.pop(key, None)
    with tempfile.TemporaryDirectory(dir=ROOT/'.dev') as tmp:
        proj = Path(tmp)/'MazeDev'
        shutil.copytree(ROOT/'MazeDev', proj, ignore=shutil.ignore_patterns('*.csv', 'debug', 'signs', '__pycache__'))
        student = proj/'controllers/maze_explorer'
        referee = proj/'controllers/maze_supervisor'
        print('Starting', name, flush=True)
        with log.open('w') as output:
            proc = subprocess.Popen([str(WEBOTS/'Contents/MacOS/webots'), '--mode=fast','--batch',
                                     '--stdout','--stderr','--port=1248','--no-rendering',str(proj/'worlds/random_maze.wbt')],
                                    env=env, stdout=output, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 240
                while proc.poll() is None and time.monotonic() < deadline:
                    time.sleep(.25)
                    text = log.read_text(errors='replace')
                    if '[stop]' in text or 'Traceback' in text:
                        break
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=12)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
            for source in [*student.glob('*.csv'), *student.glob('*.py'), *referee.glob('*.csv')]:
                shutil.copy2(source, folder/source.name)
            if (student/'signs').exists():
                shutil.copytree(student/'signs',folder/'signs')
    text = log.read_text()
    if '[stop]' not in text or 'map maze417 loaded' not in text or 'seed 12345' not in text:
        raise RuntimeError(f'Cannot validate {log}')
    evaluate(folder)
    preflight(folder)


if __name__ == '__main__':
    target = ROOT/'runs'/'task_c'
    for name in (sys.argv[1:] or ['on1','on2','on3','off1','off2','off3']):
        if name not in ('on1','on2','on3','off1','off2','off3'):
            raise ValueError(name)
        trial(name[:-1], int(name[-1]), target)
