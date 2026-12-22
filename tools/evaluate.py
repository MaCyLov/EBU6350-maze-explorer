"""Offline checks for archived runs only. Never loaded by the live controller."""
import csv
import json
import re
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with path.open(newline='') as f:
        return list(csv.reader(f))


def matched(folder):
    est = np.loadtxt(folder / 'pose_log.csv', delimiter=',', ndmin=2)
    true = np.loadtxt(folder / 'maze_run.csv', delimiter=',', skiprows=1, ndmin=2)
    times, i, j = np.intersect1d(np.rint(est[:, 0]*1000).astype(int),
                                 np.rint(true[:, 0]*1000).astype(int), return_indices=True)
    if not len(times) or len(times) < min(len(est),len(true)) - 1:
        raise ValueError(f'{folder}: only {len(times)}/{len(est)} matched samples')
    return times / 1000, est[i], true[j], np.linalg.norm(est[i, 1:3] - true[j, 1:3], axis=1)


def ground_map(name):
    """Intersect the four edge midpoints of each cell with referee wall boxes."""
    data = json.loads((ROOT / 'MazeDev/mazes' / (name + '.json')).read_text())
    boxes = np.array(data['boxes'])
    walls = np.zeros((15, 15), int)
    for r, c in np.ndindex(15, 15):
        for bit, dx, dy in [(1, 0, 1), (2, 1, 0), (4, 0, -1), (8, -1, 0)]:
            x = .25*(c+.5) + dx*.125
            y = -.25*(r+.5) + dy*.125
            if np.any((abs(boxes[:, 0]-x) <= boxes[:, 3]/2) &
                      (abs(boxes[:, 1]-y) <= boxes[:, 4]/2)):
                walls[r, c] |= bit
    reach = {(0, 0)}
    todo = list(reach)
    while todo:
        r, c = todo.pop()
        for bit, dr, dc in [(1,-1,0), (2,0,1), (4,1,0), (8,0,-1)]:
            nxt = r+dr, c+dc
            if not walls[r,c] & bit and nxt not in reach:
                reach.add(nxt)
                todo.append(nxt)
    return walls, reach


def evaluate(folder):
    log = (folder / 'console.log').read_text()
    rows = read_csv(folder / 'run_truth.csv')
    name, seed = rows[1][:2]
    if f'map {name} loaded' not in log or f'seed {seed}' not in log:
        raise ValueError('Referee output does not match console')
    t, est, true, error = matched(folder)
    goal = re.search(r'GOAL reached at t = ([\d.]+)', log)
    stop = float(goal[1]) if goal else t[-1]
    keep = t <= stop + .005
    walls, reach = ground_map(name)
    actual = {(int(-y*4), int(x*4)) for x, y in true[keep, 1:3]} & reach
    saved = np.loadtxt(folder / 'wallmap.csv', delimiter=',', dtype=int)
    wrong = sum(int(saved[cell] ^ walls[cell]).bit_count() for cell in actual)
    signs = {int(n): (int(r), int(c), int(d)) for _, _, n, r, c, d, *_ in rows[1:13]}
    found = read_csv(folder / 'signs_found.csv')[1:]
    correct, side_ok = 0, 0
    for num, score, r, c, side, at in found:
        rr, cc, dd = signs[int(num)]
        correct += abs(rr-int(r)) + abs(cc-int(c)) <= 2
        side_ok += (rr, cc, 'ENWS'[dd-1]) == (int(r), int(c), side)
    interventions = read_csv(folder / 'confidence_log.csv')[1:]
    events = [float(error[np.where(t == float(row[0]))[0][0]]) for row in interventions]
    print(name, seed, 'goal', goal[1] if goal else None, 'duration', t[-1])
    print('visited/reachable', len(actual), len(reach), 'wall accuracy',1-wrong/(4*len(actual)),
          'correct/found',correct,len(found),'exact incl side',side_ok)
    print('error mean/max (cm)', round(error[keep].mean()*100,3),round(error[keep].max()*100,3),
          'check errors (cm)',np.round(np.array(events)*100,2))
    for _, n, row, col, kind, x, y in rows[14:]:
        hx, hy = (.125, .0625) if kind == 'EW' else (.0625, .125)
        contact = np.zeros(len(t),bool)
        for side in (-1,1):
            wx = true[:,1] - side*.026*np.sin(true[:,3])
            wy = true[:,2] + side*.026*np.cos(true[:,3])
            contact |= (abs(wx-float(x)) < hx) & (abs(wy-float(y)) < hy)
        if contact.any():
            print('ice',n,row,col,'first', t[contact][0], 'last', t[contact][-1])


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        evaluate(Path(arg))
