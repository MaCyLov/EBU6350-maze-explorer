"""Rebuild the Task C figures and per-trial statistics from the raw run folders."""
import csv
import json
import re
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from evaluate import matched, ROOT, read_csv


def analyse():
    out = ROOT/'analysis/task_c_v5'
    out.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(7,3.35), layout='constrained')
    trials, events, groups, samples = [], [], {}, {}
    base = ROOT/'runs/task_c_v5'
    for mode, colour in [('off','#c25117'), ('on','#006c86')]:
        means, curves = [], []
        for i, style in enumerate(['-', '--', ':'],1):
            name = f'{mode}{i}'
            folder = base/name
            for source in (ROOT/'MazeDev/controllers/maze_explorer').glob('*.py'):
                assert (folder/source.name).read_bytes() == source.read_bytes()
            log = (folder/'console.log').read_text()
            assert 'map maze417 loaded' in log and 'seed 12345' in log
            assert f'rule={mode=="on"} trial={mode}' in log
            stop, reason = re.search(r'\[stop\] t=([\d.]+) reason=(\S+)',log).groups()
            assert reason in ('600s','goal','proximity')
            t, _, _, errors = matched(folder)
            assert t[-1] == float(stop)
            means.append(float(errors.mean()*100))
            curves.append(np.column_stack([t,errors]))
            checks = read_csv(folder/'confidence_log.csv')[1:]
            high = low = 0
            for stamp, confidence, dx, dy, dh in checks:
                idx = np.searchsorted(t,float(stamp))
                assert t[idx] == float(stamp)
                err = errors[idx]
                high += int(err > .10)
                low += int(err < .03)
                events.append([name, stamp, confidence, dx,dy,dh,err*100,
                               'high' if err>.10 else 'unnecessary' if err<.03 else 'intermediate'])
            trials.append([name,reason,float(stop),len(t),means[-1],float(errors.max()*100),len(checks),high,low])
            ax.plot(t,errors*100,linestyle=style,linewidth=1.15-.22*i,color=colour,
                    alpha=.83,label=mode.upper()+f' {i}')
        groups[mode] = dict(mean=np.mean(means),minimum=min(means),maximum=max(means),
                            identical=all(np.array_equal(x,curves[0]) for x in curves))
        samples[mode] = curves[0]
    for filename,header,rows in [('trials','trial,reason,stop_s,N,mean_cm,max_cm,firings,high,unnecessary',trials),
                                 ('events','trial,time,confidence,dx,dy,dheading,error_cm,classification',events)]:
        with (out/(filename+'.csv')).open('w',newline='') as f:
            w=csv.writer(f, lineterminator='\n')
            w.writerow(header.split(','))
            w.writerows(rows)
    reduction = 100*(1-groups['on']['mean']/groups['off']['mean'])
    data = dict(groups=groups, reduction_pct=reduction, supported=bool(reduction>=10))
    (out/'comparison.json').write_text(json.dumps(data,indent=2))
    print(data)
    ax.set(xlabel='Simulation time (s)',ylabel='Position error (cm)',xlim=(0,600),ylim=(0,None))
    ax.legend(loc='upper center',bbox_to_anchor=(.5,1.19),ncol=6,handlelength=1.4,columnspacing=1.1,
              fontsize=9,frameon=False)
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',color='#dadfe3',linewidth=.55)
    if np.array_equal(samples['on'], samples['off']):
        ax.text(.98,.96,'All six traces coincide',ha='right',va='top',
                transform=ax.transAxes,backgroundcolor='white')
    for fmt in ('png','pdf'):
        fig.savefig(out/f'six_trials.{fmt}',dpi=240)


if __name__ == '__main__':
    analyse()
