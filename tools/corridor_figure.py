"""Offline comparison of the previously problematic northbound corridor."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from evaluate import ROOT, matched

fig, ax = plt.subplots(figsize=(7, 3.1), layout='constrained')
for version, label, colour in [('v4', 'Previous', '#b34714'), ('v5', 'With floor seam', '#006c86')]:
    folder = ROOT/'runs'/('monitor_' + version)/'maze417'
    t, pose, truth, _ = matched(folder)
    window = (t >= 1333) & (t <= 1346)
    # Northward travel, so x is the transverse coordinate in both traces.
    transverse = np.abs(pose[window, 1] - truth[window, 1]) * 1000
    ax.plot(t[window], transverse, color=colour, linewidth=2,
            label=f'{label}   {max(transverse):.1f} mm peak')
ax.set(xlabel='Simulation time (s)', ylabel='Lateral error (mm)', ylim=(0,34))
ax.spines[['top', 'right']].set_visible(False)
ax.legend(loc='upper center', bbox_to_anchor=(.5,1.2), ncol=2, frameon=False)
ax.grid(axis='y',color='#dadfe3',linewidth=.55)
out = ROOT/'analysis/task_c_v5'
out.mkdir(exist_ok=True)
fig.savefig(out/'corridor.png', dpi=200)
