"""Independent post-run checks, including first entry and actual final path length."""
from ast import literal_eval
from collections import deque
from pathlib import Path
import re
import sys
import numpy as np
from evaluate import evaluate, ground_map, read_csv, matched
from check_outputs import main


def audit(folder):
    print('==',folder)
    assert main(folder) == 0
    evaluate(folder)
    log=(folder/'console.log').read_text()
    maze=read_csv(folder/'run_truth.csv')[1][0]
    walls, reachable = ground_map(maze)
    times, est, truth, error = matched(folder)
    assert np.allclose(np.diff(times), .032)
    print('Matched samples', len(times), 'from', times[0], 'to', times[-1])
    if '[plan]' not in log:
        print('No final route recorded')
        return
    plan = literal_eval(re.search(r'\[plan\] (\[.*?\])',log)[1])
    table=read_csv(folder/'exploration_times.csv')[1]
    end=float(table[1])
    cells=[(int(-y*4),int(x*4)) for x,y in truth[:,1:3]]
    goal=(14,14)
    if goal not in cells:
        print('Goal not reached')
        return
    first=cells.index(goal)
    print('First goal s',times[first], 'estimated s',table[3], 'earlier visits',len(set(cells[:first])), '/',len(reachable)-1)
    path=[]
    for cell in cells[np.searchsorted(times,end):first+1]:
        if not path or path[-1]!=cell:
            path.append(cell)
    queue=deque([(path[0],0)])
    seen={path[0]}
    while queue:
        (r,c),length=queue.popleft()
        if (r,c)==goal:
            break
        for bit,dr,dc in [(1,-1,0),(2,0,1),(4,1,0),(8,0,-1)]:
            other=r+dr,c+dc
            if not (walls[r,c]&bit) and other not in seen:
                queue.append((other,length+1))
                seen.add(other)
    print('Shortest / planned / driven edges',length,len(plan),len(path)-1)
    readings=read_csv(folder/'confidence_log.csv')[1:]
    check_errors=[error[np.searchsorted(times,float(row[0]))] for row in readings]
    print('Events above 10 cm',sum(np.diff((error[:first+1]>.10).astype(int))==1),
          'checks below 3 cm / all',sum(e<.03 for e in check_errors),len(readings))
    print('All other reachable cells before goal:',set(cells[:first])==reachable-{goal})
    peak = float(error[:first+1].max())
    print('Low-error/no-check condition:', peak <= .03 and not readings)
    return dict(maze=maze, visited=len(set(cells[:first+1])), reachable=len(reachable),
                mean_mm=round(float(error[:first+1].mean())*1000, 3),
                peak_mm=round(peak*1000, 3), checks=len(readings),
                unnecessary=sum(e<.03 for e in check_errors),
                low_error_no_check=peak<=.03 and not readings,
                goal_s=times[first], shortest=length, driven=len(path)-1)


if __name__ == '__main__':
    for path in sys.argv[1:]:
        audit(Path(path))
