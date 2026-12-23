"""Deterministic vector art. Run in replication root after report.py."""
from report import *
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import sys
try:
    from figstyle import apply_house_style,audit
    plt=apply_house_style(fontsize=9)
except ImportError:
    audit=None
plt.style.use('default')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,
    'axes.linewidth':.65,'axes.labelsize':9,'axes.titlesize':9,'legend.fontsize':8,'legend.frameon':False,
    'xtick.labelsize':8,'ytick.labelsize':8,'legend.handlelength':1.5,'pdf.fonttype':42,'svg.fonttype':'none',
    'text.usetex':False,'axes.axisbelow':True,'lines.linewidth':1.5})
navy,teal,amber,slate,red='#183D5B','#08786C','#EDBD65','#D7E1E9','#A44930'
dark='#131C29'
D,A=inputs()
F=A.query('site=="FR30_farm"')
G=F.query('minutes==60')
B=pd.read_csv(OUT/'additional.csv').query('kind=="equal"')
for s in ('art','paper/figures','qa'): Path(s).mkdir(parents=True,exist_ok=True)
def save(fig,n):
    if audit: assert audit(fig,verbose=False)['ok']
    fp='paper/figures/'+n if n.startswith('Fig') else 'art/'+n
    fig.savefig(fp+'.pdf',bbox_inches='tight',pad_inches=.05)
    fig.savefig('art/'+n+'.svg',bbox_inches='tight',pad_inches=.05)
    fig.savefig('qa/'+n+'.png',dpi=150,bbox_inches='tight')
    if '--raster' in sys.argv:fig.savefig('art/'+n+'.png',dpi=1250,bbox_inches='tight')
    plt.close(fig)
def panel(ax,name):
    ax.set_title(name,loc='left',fontweight='bold',pad=6)
def grid(ax):
    ax.grid(color='#DCE2E6',lw=.55,axis='y')
fig,axs=plt.subplots(1,2,gridspec_kw={"wspace":.12},figsize=(6.55,2.4),layout='constrained',sharey=True)
for j,ax in enumerate(axs):
    y=np.array([.8,.2])[::(1 if j==0 else -1)]
    z=[0.,.1425,0.] if j==0 else [0.,0.,.1425]
    panel(ax,['a   Surplus first','b   Headroom first'][j])
    ax.stairs(y,[0,30,60],baseline=None,color=navy,lw=2.2)
    ax.axhline(.5,ls='--',color=dark,lw=1)
    ax.fill_between([30*j,30*(j+1)],.5,.8,fc=amber,alpha=.72)
    if j==0:ax.fill_between([30,60],.2,.47075,fc=teal,alpha=.8)
    ax.text(15+30*j,.64,'Charge',ha='center',va='center',fontsize=8)
    if j==0:ax.text(45,.33,'Discharge',color='white',ha='center',va='center',fontsize=8,weight='bold')
    else: ax.text(15,.33,'Empty',color=navy,ha='center',va='center')
    ax.text(45-30*j,.56,'Export limit',ha='center',fontsize=8)
    ax.set(xlim=(0,60),ylim=(0,.88),xticks=[0,15,30,45,60],yticks=[0,.2,.5,.8],xlabel='Time (min)')
    ax.text(30,.06,['Extra export   0.1354 MWh/MW','Extra export   0 MWh/MW'][j],ha='center',fontsize=8,color=dark)
axs[0].set_ylabel('Wind power (MW/MW)')
save(fig,'Fig1')
fig,axs=plt.subplots(1,3,figsize=(6.64,2.74),layout='constrained',sharey=True)
for j,(ax,t) in enumerate(zip(axs,[60,20,10])):
    g=F[F.minutes==t] if t!=20 else B
    panel(ax,['a   Hourly','b   20 min','c   10 min'][j])
    g=g.round(9)
    z=np.unique(np.r_[0.,20.,g.lower,g.upper,g.ref])
    z=z[z<=20]
    fun=lambda k:(g[k].values[None,:]>=z[:,None]).sum(1)
    ax.stackplot(z,fun('lower'),fun('upper')-fun('lower'),108-fun('upper'),step='pre',colors=[teal,amber,slate])
    ax.step(z,fun('ref'),where='pre',c='black',lw=1.15)
    ax.axvline(10,ls=':',lw=.85,c=dark)
    ax.set(ylim=(0,108),xlim=(0,20),yticks=[0,27,54,81,108],xticks=[0,5,10,15,20])
axs[0].set_ylabel('Candidate count')
fig.supxlabel('Target (kW/MW)',fontsize=9,y=.119)
fig.legend(handles=[Patch(color=c,label=t) for c,t in zip([teal,amber,slate],['Guaranteed','Ambiguous','Excluded'])]+[Line2D([],[],c=dark,label='Reference passes')],loc='outside lower center',ncols=4)
fig.get_layout_engine().set(rect=(0,.077,1,.923))
save(fig,'Fig2')
fig,axs=plt.subplots(1,3,figsize=(6.65,3.55),sharey=True,layout='constrained')
for j,(q,ax) in enumerate(zip([.25,.5,.75],axs)):
    g=pd.concat([F[F.q==q],B[B.q==q]])
    panel(ax,'abc'[j]+'   Export limit '+str(q))
    L=g[g.minutes==60].sort_values(['E','P'])
    status=np.where(L.ref>=10,1,0).reshape(9,4)
    ax.imshow(status,cmap=ListedColormap([slate,teal]),vmin=0,vmax=1,origin='lower',aspect='auto')
    for i,e in enumerate(sorted(g.E.unique())):
        for k,p in enumerate(sorted(g.P.unique())):
            y=g[(g.E==e)&(g.P==p)]
            y=y[(y.lower>=10)|(y.upper<10)]
            val=int(y.minutes.max()) if len(y) else 1
            ax.text(k,i,str(val),ha='center',va='center',fontsize=8,c='white' if status[i,k] else dark)
    ax.set_xticks(range(4),['.125','.25','.375','.5'])
    ax.set_yticks(range(9),[str(k).rstrip('0').rstrip('.') for k in sorted(g.E.unique())])
    ax.set_xticks(np.arange(.5,3.6),minor=True)
    ax.set_yticks(np.arange(.5,8.6),minor=True)
    ax.tick_params(which='minor',length=0)
    ax.grid(which='minor',lw=1,color='white')
axs[0].set_ylabel('Usable energy (MWh/MW)')
fig.supxlabel('Battery power (MW/MW)',fontsize=9,y=.104)
fig.legend(handles=[Patch(color=teal,label='Reference passes'),Patch(color=slate,label='Reference fails')],loc='outside lower center',ncols=2)
fig.get_layout_engine().set(rect=(0,.067,1,.933))
save(fig,'Fig3')
fig,axs=plt.subplots(1,2,figsize=(6.56,2.67),layout='constrained')
def widths(ax,x,y,t):
    panel(ax,t)
    x=np.array(x)
    y=np.array(y)
    high=max(x.max(),y.max())*1.08
    ax.plot([0,high],[0,high],ls='--',lw=1,c='#6C767A')
    ax.scatter(x,y,s=17,edgecolors='white',linewidth=.3,c=navy,alpha=.77)
    ax.set_xlim(0,high)
    ax.set_ylim(0,high)
    ax.set_xlabel('Three 20 min summaries')
    grid(ax)
    ax.text(.05,.91,'Equal width',ha='left',va='top',transform=ax.transAxes,color='#505C61',fontsize=8)
b=B.merge(G,on=['q','P','E'])
o=pd.read_csv(OUT/'halfgrid.csv')
widths(axs[0],b.upper_x-b.lower_x,b.cu-b.cl,'a   Aligned thresholds')
widths(axs[1],o.upper-o.lower,o.U9-o.L9,'b   Intermediate thresholds')
axs[0].set_ylabel('Nine hourly values')
fig.supxlabel('Width of additional export interval (kW/MW)',fontsize=9)
save(fig,'Fig4')
fig,ax=plt.subplots(figsize=(6.52,2.98),layout='constrained')
g=F.query('q==.5 & P==.5 & E==.5')
for j,k in enumerate([60,30,15,10,5,'K']):
    r=g[g.minutes==(60 if k=='K' else k)].iloc[0]
    l,u=(r.cl,r.cu) if k=='K' else (r.lower,r.upper)
    ax.plot([l,u],[j,j],color=teal if l>=10 else navy,lw=3,marker='|',ms=10,mew=1.7)
    ax.text(u+.2,j,f'{l:.2f} to {u:.2f}',va='center',fontsize=8)
ax.axvline(10,c=red,lw=1.25,ls='--')
ax.set_yticks(range(6),['Hourly','30 min','15 min','10 min','5 min','Nine hourly values'])
ax.set(xlim=(7.4,22.9),ylim=(5.65,-.7),xlabel='Additional export (kW per MW of wind capacity)')
ax.set_title('Which wind records establish a 10 kW/MW battery target?',fontsize=11,weight='bold',loc='left',pad=22)
ax.text(0,1.055,'France   |   1,166 h   |   0.5 MW limit and 0.5 MW / 0.5 MWh battery per MW   |   95% each way',transform=ax.transAxes,fontsize=8)
ax.legend(handles=[Line2D([],[],lw=2,c=navy,label='Ambiguous'),Line2D([],[],lw=2,c=teal,label='Guaranteed'),Line2D([],[],c=red,ls='--',label='Target')],loc='lower right',borderaxespad=.2)
save(fig,'Graphical_Abstract')


