"""Build a standalone candidate, without replacing the stable project or media."""
from zipfile import ZipFile, ZIP_DEFLATED
from check_outputs import main
from evaluate import ROOT, read_csv


def build():
    src = ROOT/'MazeDev/controllers/maze_explorer'
    run = ROOT/'runs/monitor_v5/maze850'
    assert main(run) == 0
    assert read_csv(run/'run_truth.csv')[1][:2] == ['maze850', '1797907966']
    assert 'GOAL reached' in (run/'console.log').read_text()
    assert len(list((run/'signs').glob('sign_*.png'))) == 12
    for file in src.glob('*.py'):
        for folder in [run, *(ROOT/'runs/task_c_v5'/f'{mode}{i}'
                             for mode in ['on','off'] for i in range(1,4))]:
            assert file.read_bytes() == (folder/file.name).read_bytes()
    target = ROOT/'deliverables/v5/Webots-project.zip'
    target.parent.mkdir(exist_ok=True)
    # Preserve the stable package's allow-list. Replace all student outputs
    # from one complete run, never from a working copy or the diagnostic.
    with ZipFile(ROOT/'deliverables/Webots-project.zip') as stable:
        names = set(stable.namelist()) | {str((src/'monitor.py').relative_to(ROOT))}
        with ZipFile(target, 'w', ZIP_DEFLATED) as archive:
            for name in sorted(names):
                path = ROOT/name
                if src in path.parents and (path.suffix == '.csv' or path.parent.name == 'signs'):
                    path = run/path.relative_to(src)
                elif path.parent.name == 'maze_supervisor' and path.suffix == '.csv':
                    path = run/path.name
                elif not (path.parent == src and path.suffix == '.py') and name != 'MazeDev/README.txt':
                    assert path.read_bytes() == stable.read(name), name
                archive.write(path, name)
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        assert not any('probe' in n or 'diagnostic' in n for n in archive.namelist())
        print(target, len(archive.namelist()), 'entries verified')


if __name__ == '__main__':
    build()
