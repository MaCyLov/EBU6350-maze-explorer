"""Create the group archive from the exact controller, outputs and media that were verified."""
import zipfile
from pathlib import Path
from check_outputs import main
from evaluate import ROOT

project=ROOT/'MazeDev'
controller=project/'controllers/maze_explorer'
dest=ROOT/'deliverables'
evidence=ROOT/'runs/video2'
assert main(controller)==0
for f in [*controller.glob('*.py'), *controller.glob('*.csv'), *controller.glob('signs/*.png')]:
    assert f.read_bytes()==(evidence/f.relative_to(controller)).read_bytes(), f
for d in (ROOT/'runs/task_c').iterdir():
    if d.is_dir():
        for f in controller.glob('*.py'):
            assert f.read_bytes()==(d/f.name).read_bytes()
assert len(list((controller/'signs').glob('sign_*.png')))==12
with zipfile.ZipFile(ROOT/'ProjectPack_v2.zip') as old:
    for item in old.namelist():
        rel=Path(item).relative_to('ProjectPack')
        if rel.suffix in {'.json','.wbt','.proto','.py','.png'} or rel.name=='check_outputs.m':
            assert (project/rel).read_bytes()==old.read(item)
for group in [False,True]:
    target=dest/('EBU6350-group.zip' if group else 'Webots-project.zip')
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in sorted(project.rglob('*')):
            if not f.is_file() or f.name.startswith('.') and f.suffix!='.wbproj' or '__pycache__' in f.parts:
                continue
            z.write(f,f.relative_to(ROOT))
        if group:
            for name in ['Report.pdf','Webots-demo.mp4','Presentation.pdf']:
                z.write(dest/name,name)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        print(target.name,len(z.namelist()),'entries OK')
