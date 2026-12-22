"""Incremental evidence files. The referee can stop a run at any time."""
from pathlib import Path
from csv import writer
from grid import SIDE


def table(name, rows):
    tmp = Path(name + '.tmp')
    with tmp.open('w', newline='') as f:
        writer(f).writerows(rows)
    tmp.replace(name)


class Evidence:
    def __init__(self):
        folder = Path('signs')
        folder.mkdir(exist_ok=True)
        for old in folder.glob('sign_*.png'):
            old.unlink()
        self.pose = open('pose_log.csv', 'w', buffering=1)
        self.checks = open('confidence_log.csv', 'w', buffering=1)
        self.checks.write('time,confidence,dx,dy,dheading\n')
        self.signs = {}
        self.end = self.goal = 0.
        self.start = 0.

    def record(self, grid, t):
        table('wallmap.csv', grid.table())
        table('signs_found.csv', [['number','score','row','col','side','time'],
              *[[k, round(s, 5), *cell, SIDE[d], round(at, 3)]
                for k, (s, cell, d, at) in sorted(self.signs.items())]])
        table('exploration_times.csv', [
            'explore_start_s,explore_end_s,explore_duration_s,goal_reached_s,cells_visited,signs_found'.split(','),
            [self.start, self.end, round((self.end or t) - self.start, 3), self.goal,
             len(grid.visited), len(self.signs)]])
