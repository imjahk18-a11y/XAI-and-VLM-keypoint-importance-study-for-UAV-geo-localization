import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
from src.data_adapter import HOME

def draw(pred,at,accuracy,stats,curve,usage,master,tune,method):
    folder=HOME/'figures'
    folder.mkdir(exist_ok=True)
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'figure.figsize':(7.8,4.4),'pdf.fonttype':42,'svg.fonttype':'none'})
    colors=['#315d78','#bb7940','#397c6e','#704f85']
    def finish(fig,name):
        fig.tight_layout()
        for ext in ['png','pdf','svg']:
            fig.savefig(folder/(name+'.'+ext),dpi=165,bbox_inches='tight')
        svg=folder/(name+'.svg')
        svg.write_text('\n'.join(line.rstrip() for line in svg.read_text(encoding='utf-8').splitlines())+'\n',encoding='utf-8')
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,3))
    ax.set_axis_off()
    for y,head,body in [(.72,'Matching IG','Image or feature input   →   matching score   →   attribution'),(.30,'LocIG','Correspondence weights   →   weighted homography   →   projected center (x, y)')]:
        ax.text(.02,y,head,fontweight='bold',color=colors[0],transform=ax.transAxes)
        ax.text(.02,y-.14,body,transform=ax.transAxes)
    finish(fig,'pipeline')
    attr=at.query("condition=='A' and split=='heldout' and target=='displacement'")
    for name,methods in [('attribution',['integrated_gradients','LocIG']),('jacobian',['Jacobian','LocIG'])]:
        fig,ax=plt.subplots()
        for i,m in enumerate(methods):
            z=attr[attr.method==m].set_index('stage').loc[['fixed','magsac']]
            y=np.arange(2)+.13*(2*i-1)
            ax.errorbar(z.rho,y,xerr=np.array([z.rho-z.rho_lo,z.rho_hi-z.rho]),fmt='o',capsize=4,label=m,color=colors[i])
        ax.axvline(0,color='#999999',lw=1)
        ax.set(yticks=[0,1],yticklabels=['Fixed inliers, weighted DLT','Full MAGSAC++ refit'],xlabel='Mean frame Spearman correlation (95% scene bootstrap CI)')
        ax.legend();finish(fig,name)
    held=pred.query("map=='selected' and split=='heldout'")
    methods=['Original','Geometry','Jacobian+Reliability',method]
    selected=accuracy.query("condition=='A' and split=='heldout'").set_index('method').loc[methods]
    fig,ax=plt.subplots()
    for i,m in enumerate(methods):
        vals=np.sort(held[held.method==m].error)
        grid=np.arange(0,np.ceil(vals[-1]/5)*5+5,5)
        ax.step(grid,np.searchsorted(vals,grid,side='right')/len(vals),where='post',lw=1.2,label=m,color=colors[i])
    ax.set(xlabel='Localization error (m)',ylabel='Fraction of held-out frames');ax.legend();finish(fig,'error_cdf')
    fig,ax=plt.subplots();ax.barh(methods,selected.RMSE,color=colors)
    ax.set(xlabel='Held-out RMSE (m)')
    for i,v in enumerate(selected.RMSE):ax.text(v*.98,i,f'{v:.3f}',va='center',ha='right',color='white')
    finish(fig,'rmse')
    fig,ax=plt.subplots()
    for i,m in enumerate(methods):
        ks=[5,10,20,50,100];ax.plot(ks,[selected.loc[m,'recall'+str(k)] for k in ks],marker='o',label=m,color=colors[i],lw=1)
    ax.set(xlabel='Error threshold (m)',ylabel='Held-out recall');ax.yaxis.set_major_formatter(PercentFormatter(1));ax.legend();finish(fig,'recall')
    fig,ax=plt.subplots()
    for i,m in enumerate(['Confidence','Geometry','Jacobian','LocIG']):
        z=curve.query("map=='selected' and split=='heldout' and method==@m")
        ax.plot(z.fraction,z.rmse,marker='o',color=colors[i],label=m)
    ax.xaxis.set_major_formatter(PercentFormatter(1));ax.set(xlabel='Fraction removed, highest score first',ylabel='Held-out RMSE (m)');ax.legend();finish(fig,'deletion')
    fig,ax=plt.subplots()
    for i,m in enumerate(['Original',method]):
        z=accuracy.query("split=='heldout' and method==@m").set_index('condition').loc[['A','B','C','D']]
        ax.bar(np.arange(4)+.18*(2*i-1),z.RMSE,.35,label=m,color=colors[i])
    ax.set(xticks=range(4),xticklabels=['All selected','Inside','Outside','Oracle'],ylabel='Held-out RMSE (m)');ax.legend();finish(fig,'map_conditions')
    fig,ax=plt.subplots()
    z=accuracy.query("split=='heldout' and condition=='A'").set_index('method')
    names=['Uniform','Confidence','Robust','Geometry','Jacobian+Reliability','LocIG',method,'NoSpatial','NoRobust']
    ax.barh(names,z.loc[names].RMSE-z.loc['Original','RMSE'],color=colors[0]);ax.set(xlabel='RMSE difference from original (m; positive is worse)');finish(fig,'ablation')
    fig,ax=plt.subplots()
    for i,m in enumerate(methods):
        ax.scatter(selected.loc[m,'cpu_ms'],selected.loc[m,'RMSE'],label=m,color=colors[i])
    ax.set(xlabel='Timed geometry components (ms/frame)',ylabel='Held-out RMSE (m)');ax.legend();finish(fig,'runtime_accuracy')
