"""Compare the stable and candidate runs with the same maze and sign seed."""
import csv
from audit_run import audit
from evaluate import ROOT, read_csv


def compare(version):
    rows = []
    for maze, old in [('maze850', 'video2'), ('maze771', 'rehearsal'),
                      ('maze977', 'marker'), ('maze417', 'monitor_v2/maze417')]:
        baseline = ROOT/'runs'/old
        revised = ROOT/'runs'/version/maze
        assert (baseline/'run_truth.csv').read_bytes() == (revised/'run_truth.csv').read_bytes()
        for src in (ROOT/'MazeDev/controllers/maze_explorer').glob('*.py'):
            assert (revised/src.name).read_bytes() == src.read_bytes(), src.name
        for folder in (baseline, revised):
            row = audit(folder)
            assert row and row['maze'] == maze
            assert row['visited'] == row['reachable']
            assert row['shortest'] == row['driven']
            assert (baseline/'wallmap.csv').read_bytes() == (folder/'wallmap.csv').read_bytes()
            truth = read_csv(folder/'run_truth.csv')[1:13]
            exact = {(int(n),int(r),int(c),'ENWS'[int(d)-1]) for _,_,n,r,c,d,*_ in truth}
            signs = read_csv(folder/'signs_found.csv')[1:]
            assert {(int(n),int(r),int(c),d) for n,_,r,c,d,_ in signs} == exact
            rows.append(dict(source=str(folder.relative_to(ROOT)), **row))
    with (ROOT/'analysis'/f'{version}.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    compare('monitor_v4')
