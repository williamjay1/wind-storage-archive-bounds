from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_compat
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'paper/figures';OUT.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':9,'legend.fontsize':8,'pdf.fonttype':42,'axes.linewidth':.7})
colors=['#176B87','#D27831','#7654A3']
def save(fig,name):
    fig.savefig(OUT/(name+'.pdf'),bbox_inches='tight')
    fig.savefig(OUT/(name+'.png'),dpi=1000,bbox_inches='tight')
    fig.savefig(OUT/(name+'_preview.png'),dpi=150,bbox_inches='tight')
    plt.close(fig)

fig,ax=plt.subplots(2,2,figsize=(6.6,4.2),sharex=True,layout='constrained')
for j,x in enumerate([np.array([1,1,1,0,0,0.]),np.array([0,0,0,1,1,1.])]):
    state=[0.];delivered=0.
    for p in x:
        s=state[-1];s=min(.25,s+.95*min(max(p-.5,0),.5)/6)
        d=min(s,min(max(.5-p,0),.5)/(.95*6));s-=d
        state.append(s);delivered+=(min(p,.5)+.95*d*6)/6
    times=np.arange(7)/6
    ax[0,j].stairs(x,times,color=colors[j],linewidth=1.8,label='Production')
    ax[0,j].axhline(.5,color='0.4',ls='--',lw=1,label='Export limit')
    ax[0,j].text(.03,.91,('a' if j==0 else 'b')+('  Surplus first' if j==0 else '  Deficit first'),transform=ax[0,j].transAxes)
    ax[0,j].set_ylim(-.05,1.25);ax[0,j].set_ylabel('Power (MW/MW)')
    ax[1,j].plot(times,state,color=colors[j],marker='o',markersize=3)
    ax[1,j].axhline(.25,color='0.5',ls=':',lw=1)
    ax[1,j].set_ylim(-.015,.30);ax[1,j].set_xlabel('Time within block (h)');ax[1,j].set_ylabel('Stored energy (MWh/MW)')
    ax[1,j].text(.03,.86,f'Delivery: {delivered:.4f} MWh/MW',transform=ax[1,j].transAxes)
ax[0,0].legend(loc='upper right',bbox_to_anchor=(1,.84),frameon=False)
save(fig,'figure1_orders')

k=pd.read_csv(ROOT/'results/kelmarsh_main_validation.csv');s=pd.read_csv(ROOT/'results/smarteole_main_validation.csv');s=s[s.count_threshold==30]
fig,axes=plt.subplots(1,2,figsize=(6.8,3.25),layout='constrained',sharey=True)
for ax,d,label in zip(axes,[k,s],['a  Kelmarsh','b  Sole du Moulin Vieux']):
    for color,E in zip(colors,[.25,.5,1.]):
        z=d[d.energy==E]
        ax.scatter(z.gain_lower/z.storage_gain,z.gain_upper/z.storage_gain,s=15,alpha=.55,color=color,edgecolors='none',label=f'E = {E:g}')
    ax.axvline(1,color='0.45',ls='--',lw=.8);ax.axhline(1,color='0.45',ls='--',lw=.8)
    ax.set_xlim(-.04,1.05);ax.set_ylim(.92,3.55);ax.set_xlabel('Lower bound / reference storage gain')
    ax.text(.03,.95,label,transform=ax.transAxes,va='top')
axes[0].set_ylabel('Upper bound / reference storage gain');axes[0].legend(frameon=False,loc='upper left',bbox_to_anchor=(0,.86))
save(fig,'figure2_gain_certificates')

r=pd.read_csv(ROOT/'results/ambiguity_witnesses.csv')
fig,axes=plt.subplots(1,2,figsize=(6.8,3.35),layout='constrained')
for field,color,offset,label in [('outer_relative_width',colors[0],1,'Outer certificate'),('constructive_relative_width',colors[1],-1,'Compatible spread'),('ordering_only_relative_width',colors[2],0,'Fixed values, reordered')]:
    z=r.groupby('archive_minutes')[field].agg(['min','median','max'])
    axes[0].errorbar(z.index+offset,z['median'],yerr=[z['median']-z['min'],z['max']-z['median']],color=color,fmt='o-',lw=1.6,elinewidth=.8,capsize=3,markersize=4,label=label)
axes[0].axhline(1,color='0.6',ls=':',lw=.8)
axes[0].set_ylabel('Width / reference storage gain');axes[0].yaxis.set_major_formatter(PercentFormatter(1));axes[0].set_ylim(0,3.05)
axes[0].legend(frameon=False,loc='upper left');axes[0].set_title('a  Ambiguity bounds',loc='left',fontsize=9,pad=9)
for E,color,shift in zip([.25,.5,1.],colors,[-1,0,1]):
    z=r[r.energy==E]
    axes[1].scatter(z.archive_minutes+shift,z.inner_outer_ratio,color=color,s=15,alpha=.65,edgecolors='none',label=f'E = {E:g}')
axes[1].set_ylim(.6,.96);axes[1].set_ylabel('Compatible spread / outer width');axes[1].yaxis.set_major_formatter(PercentFormatter(1))
axes[1].set_title('b  Constructive coverage',loc='left',fontsize=9,pad=9);axes[1].legend(frameon=False,loc='upper right')
for ax in axes:ax.set_xticks([10,30,60]);ax.set_xlabel('Archive interval (min)')
save(fig,'figure3_archive_resolution')

g=pd.read_csv(ROOT/'results/kelmarsh_sensitivity.csv');g=g[g.eta==.95]
exact=pd.read_csv(ROOT/'results/kelmarsh_exact_sensitivity.csv');exact=exact[exact.eta==.95]
g=g.merge(exact[['unit','energy','lower']].rename(columns={'lower':'exact'}),on=['unit','energy'],validate='many_to_one')
b=pd.read_csv(ROOT/'results/exact_benchmark.csv');b=b[b['count']==60]
fig,axes=plt.subplots(1,2,figsize=(6.8,3.15),layout='constrained')
for grid,color,label in zip([0,257,1025],colors,['Exact','257 nodes','1025 nodes']):
    z=b[b.grid==grid].sort_values('blocks')
    axes[0].errorbar(z.blocks,z.seconds_median,yerr=[z.seconds_median-z.seconds_min,z.seconds_max-z.seconds_median],fmt='o-',color=color,label=label,lw=1.2,markersize=3,capsize=3)
axes[0].set_xscale('log');axes[0].set_yscale('log');axes[0].set_xticks([24,168,8760],['24','168','8760'])
axes[0].set_xlabel('Number of blocks');axes[0].set_ylabel('Runtime (s)');axes[0].set_title('a  Summary calculation',loc='left',fontsize=9,pad=10)
axes[0].legend(frameon=False,loc='upper left')
for key,z in g.groupby(['unit','energy']):
    z=z.sort_values('grid');axes[1].plot(z.grid,np.maximum(z.exact-z.lower,1e-10),color='#176B87',alpha=.4,lw=.8,marker='o',markersize=2)
axes[1].set_yscale('log');axes[1].set_xscale('log',base=2);axes[1].set_xticks([65,257,1025],['65','257','1025'])
axes[1].set_xlabel('State grid nodes');axes[1].set_ylabel('Exact value minus lower value (MWh/MW)');axes[1].set_title('b  Discretization error',loc='left',fontsize=9,pad=10)
save(fig,'figure4_precision_comparison')
print('Created four vector PDF figures, 1000 dpi PNGs and previews',flush=True)
