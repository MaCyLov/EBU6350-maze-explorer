"""Draw the measured map and the full-run comparison from an archived run."""
from pathlib import Path
import sys, re
from ast import literal_eval
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from evaluate import ROOT, matched, read_csv, evaluate

folder=Path(sys.argv[1])
evaluate(folder)
t,est,true,errors=matched(folder)
log=(folder/'console.log').read_text()
goal=float(re.search(r'GOAL reached at t = ([\d.]+)', log)[1])
plan=literal_eval(re.search(r'\[plan\] (\[.*\])', log)[1])
end=float(read_csv(folder/'exploration_times.csv')[1][1])
mask=t<=goal+.005
w=np.loadtxt(folder/'wallmap.csv',delimiter=',',dtype=int)
print('final edges',len(plan),'end',end, 'goal',goal)
fig,ax=plt.subplots(figsize=(4.6,4.3),layout='constrained')
for row,col in np.ndindex(15,15):
    if w[row,col]==15:
        ax.add_patch(plt.Rectangle((col,row),1,1,color='#e6ebef',lw=0))
    for bit,dx,dy,u,v in [(1,0,0,1,0),(2,1,0,1,1),(4,0,1,1,1),(8,0,0,0,1)]:
        if w[row,col] & bit and w[row,col]!=15:
            ax.plot([col+dx,col+u],[row+dy,row+v],lw=1.2,color='#15283c')
for k in read_csv(folder/'run_truth.csv')[14:]:
    _,n,r,c,kind,x,y=k
    a,b=(1.,.5) if kind=='EW' else (.5,1.)
    ax.add_patch(plt.Rectangle((float(x)*4-a/2,-float(y)*4-b/2),a,b,fc='#6bc8f1',lw=0))
for cond,color,width in [(t<end,'#00858a',.9),(t>=end,'#cb5019',1.8)]:
    seg=true[cond & mask]
    ax.plot(4*seg[:,1],-4*seg[:,2],lw=width,color=color)
for row in read_csv(folder/'signs_found.csv')[1:]:
    n,score,r,c,s,at=row
    ax.text(int(c)-.5,int(r)-.5,n,fontsize=7.6,ha='center',va='center',color='white',
            bbox=dict(boxstyle='circle,pad=0.18',fc='#134697',ec='none'))
ax.set(xticks=[],yticks=[],xlim=(-.1,15.1),ylim=(15.1,-.1),aspect='equal')
ax.axis('off')
fig.savefig(Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'analysis/route.png',dpi=260)
