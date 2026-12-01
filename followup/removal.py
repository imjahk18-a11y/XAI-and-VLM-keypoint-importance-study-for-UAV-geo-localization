from lib import *
from ablation import geometry
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
cv2.setNumThreads(1)
labels={(r['set'],int(r['k'])):np.array([float(r['map_x']),float(r['map_y'])]) for r in csv.DictReader((P/'results/evaluation/labels.csv').read_text().splitlines())}
rows=[]
cols=['frame','scene','mode','method','direction','fraction','baseline_error','mean_m','mse','delta_m','failure','sensitivity_delta_m','a5','a10','a20','a50']
for root,r in [(root,r) for root in (P,E) for r in allrows(root)]:
    ident=frame_id(r);scene=r['set'];item=frame(root,ident)
    if not item:continue
    a,c,ids,vals=item;cache=F/('state/removal' if root==P else 'state/removal_oracle')/f'{ident}.json'
    signature=sorted(vals)
    if cache.exists():
        prev=load(cache)
        if prev['methods']==signature:
            rows.extend([z+['A' if root==P else 'D'] for z in prev['data']]);continue
    reference=labels[(scene,r['k'])]
    cv2.setRNGSeed(zlib.crc32(ident.encode())%2147483647)
    local=[];g=rng(ident); tie=g.permutation(len(ids))
    rand=[g.permutation(ids) for _ in range(30)]
    orig={(v['mode'],v['method'],v['fraction']):v for v in a['rows'] if v['method']!='random'}
    # Use the original tie-breaking seed for available top groups and their complementary bottom order.
    tie=np.random.default_rng(CONFIG['seed']+zlib.crc32(ident.encode())).permutation(len(ids))
    for mode in ['fixed','ransac']:
        base=a['base'][mode];baseline=base['error_m']
        target=np.array([v['error_m']-baseline for v in a['single'][mode]])
        orders={m:ids[np.lexsort((tie,-v))] for m,v in {**vals,'posthoc_utility':target}.items()}
        for direction in ['top','bottom','random']:
            methods=[('random',rand)] if direction=='random' else [(m,[order if direction=='top' else order[::-1]]) for m,order in orders.items()]
            for m,ranks in methods:
                for frac in CONFIG['full_fractions']:
                    n=min(len(ids),max(1,int(np.ceil(len(ids)*frac))))
                    outcomes=[]
                    for rank in ranks:
                        old=orig.get((mode,m,frac)) if direction=='top' else None
                        if old:
                            err=old['error_m'];failed=old['failed']
                        else:
                            mask=c['mask'].copy() if mode=='fixed' else np.ones(len(c['id']),bool)
                            mask[rank[:n]]=False;pred=geometry(c,mask,mode);failed=pred is None
                            err=float(np.linalg.norm((c['block']*256+256 if failed else pred)-reference)/4)
                        outcomes.append([err,err**2,err-baseline,int(failed),err-baseline+50*(int(failed)-int(base['failed'])),
                                         *[int(not failed and err<=t) for t in (5,10,20,50)]])
                    local.append([ident,scene,mode,m,direction,frac,baseline,*np.mean(outcomes,axis=0)])
    save(cache,dict(methods=signature,data=local));rows.extend([z+['A' if root==P else 'D'] for z in local])
all_data=pd.DataFrame(rows,columns=cols+['condition']);df=all_data[all_data.condition=='A'];out=[];aucs=[]
inside=set(pd.read_csv(F/'state/localizations.csv').query("condition=='A' and inside").frame)
controlled=pd.concat([all_data,df.assign(condition=np.where(df.frame.isin(inside),'B','C'))]);effects=[]
for key,g in controlled[controlled.direction!='bottom'].groupby(['condition','mode','method','direction','fraction']):
    avg,lo,hi=ci(g,'delta_m');fail,fl,fh=ci(g,'failure');effects.append([*key,len(g),avg,lo,hi,fail,fl,fh])
table('block_control/tables/condition_removal.csv',pd.DataFrame(effects,columns=['condition','mode','method','direction','fraction','n','delta_m','lo95','hi95','failure','failure_lo95','failure_hi95']))
for (mode,m,direction,frac),g in df.groupby(['mode','method','direction','fraction']):
    avg,lo,hi=ci(g,'delta_m');fmean,flo,fhi=ci(g,'failure')
    out.append(dict(mode=mode,method=m,direction=direction,fraction=frac,n=len(g),mean_m=g.mean_m.mean(),median_frame_m=g.mean_m.median(),rmse_m=np.sqrt(g.mse.mean()),
          delta_m=avg,lo95=lo,hi95=hi,failure_rate=fmean,failure_lo95=flo,failure_hi95=fhi,sensitivity_plus50_m=g.sensitivity_delta_m.mean(),
          **{k:g[k].mean() for k in ('a5','a10','a20','a50')}))
summary=pd.DataFrame(out);table('tables/feature_ablation_metrics.csv',summary)
for (mode,m,direction),g in df.groupby(['mode','method','direction']):
    pivot=g.pivot(index=['scene','frame'],columns='fraction',values='delta_m').sort_index(axis=1)
    curve=np.column_stack([np.zeros(len(pivot)),pivot.to_numpy()]);areas=np.trapz(curve,x=[0,*pivot.columns],axis=1)
    t=pivot.reset_index()[['scene','frame']].assign(auc=areas);avg,lo,hi=ci(t,'auc')
    aucs.append(dict(mode=mode,method=m,direction=direction,area_m=avg,lo95=lo,hi95=hi,n=len(t)))
table('tables/localization_deletion_auc.csv',pd.DataFrame(aucs))
for direction,name in [('top','top_feature_removal_curve'),('bottom','bottom_feature_removal_curve'),('random','random_feature_removal_curve'),('oracle','oracle_ranking_comparison')]:
    s=summary[summary['mode']=='ransac']
    s=s[s.method=='posthoc_utility'] if direction=='oracle' else s[s.direction==direction]
    plt.figure(figsize=(9,5))
    for label,g in s.groupby('direction' if direction=='oracle' else 'method'):
        plt.plot([0,*g.fraction],[0,*g.delta_m],marker='.',label=label)
    plt.legend(fontsize=7,ncol=2);plt.xlabel('Fraction of original inliers removed');plt.ylabel('Change in mean localization error (m)');fig('figures/'+name+'.png')
doc('reports/ABLATION_REPORT.md','# 특징점 제거와 위치 오차\n\n'+summary[(summary['mode']=='ransac')&(summary.fraction==.3)][['method','direction','n','delta_m','lo95','hi95','failure_rate']].to_markdown(index=False,floatfmt='.3f')+'\n\n양수는 제거 후 오차 증가다. 같은 원본 inlier ID에서 제거 개수를 올림해 맞췄다. 고정 inlier 최소제곱과 전체 대응쌍 MAGSAC++ 재실행을 따로 기록했다. 실패는 블록 중심 대체와 정확도 실패로 집계했다. 실패마다 50 m를 추가한 민감도 열도 제공한다. Random 30회는 프레임별 기댓값으로 평균하고 median_frame_m은 그 값의 프레임 중앙값이다. 사후 효용 순위는 배포 가능한 중요도가 아니다. 곡선 면적은 0~0.5 구간 미터 변화의 적분이며 매칭 점수 삭제 면적과 단위가 다르다.')
