from aggregate import *
def extended():
    rows=[];agree=[];diag=[]
    for cond,root in [('A',P),('D',E)]:
        for row in allrows(root):
            ident=frame_id(row);meta=[cond,ident,row['set'],bool(INSIDE[ident])]
            a=load(root/'results/ablation_full'/(ident+'.json'));orig=a['base']['ransac']['error_m']
            oneval=[v['error_m']-orig for v in a['single']['ransac']]
            diag.append([*meta,len(oneval),mean(np.abs(oneval)<=1e-6),mean(np.abs(oneval)<=.01)])
            if ident not in CONTROL:continue
            cached=load(P/'followup/state'/('removal' if cond=='A' else 'removal_oracle')/(ident+'.json'))['data']
            b={(r[2],r[3],r[4],r[5]):r for r in cached}
            for (mode,m,d,f),r in b.items():
                if mode!='fixed' or d!='top':continue
                robust=b.get(('ransac',m,d,f))
                if robust:rows.append([*meta,m,f,robust[9]-r[9],robust[11]-r[11],robust[10]-r[10]])
            if len(oneval)<4:continue
            a,c,ids,v=frame(root,ident);x=(c['p'][ids]-128)/128;y=(c['q'][ids]-256)/256
            u,w=y.T;X,Y=x.T
            A=np.zeros((len(ids),2,8));A[:,0,:3]=np.c_[X,Y,np.ones(len(ids))];A[:,1,3:6]=A[:,0,:3];A[:,0,6:]=np.c_[-u*X,-u*Y];A[:,1,6:]=np.c_[-w*X,-w*Y]
            base=fitting(c,ids,[],'robust')[0];truth=LAB.loc[(row['set'],row['k']),['map_x','map_y']].to_numpy(float)/4
            er=[];proj=[];condition=[]
            for j,i in enumerate(ids):
                p,_,_=fitting(c,ids,[i],'robust')
                er.append(abs(np.linalg.norm(p[0]-truth)-a['single']['ransac'][j]['error_m']))
                condition.append(np.linalg.cond(np.delete(A,j,axis=0).reshape(-1,8)))
                proj.append(np.linalg.norm(p[0]-base[0]))
            eig=np.linalg.eigvalsh(np.cov(x.T));agree.append([*meta,max(er),np.linalg.cond(A.reshape(-1,8)),eig[0]/max(eig[-1],1e-12),rho(np.array(condition),np.array(proj))])
    keys=['condition','frame','scene','inside']
    ds=pd.DataFrame(rows,columns=keys+['method','fraction','robust_minus_fixed_m','penalty50_difference_m','failure_difference'])
    output('group_stage_sensitivity',summary(ds,['method','fraction'],list(ds.columns[-3:])))
    ds=pd.DataFrame(agree,columns=keys+['max_single_replay_residual_m','design_condition','collinearity_ratio','rho_condition_displacement'])
    output('geometry_diagnostics',summary(ds,[],list(ds.columns[-4:])))
    ds=pd.DataFrame(diag,columns=keys+['inliers','share_within_1e_6_m','share_within_1cm']);output('small_utility_sensitivity',summary(ds,[],list(ds.columns[-3:])))
if __name__=='__main__':extended()
