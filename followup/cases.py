from lib import *
from ablation import geometry
from baseline import image, turn, crop_block
from zipfile import ZipFile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import ConnectionPatch
labels=pd.read_csv(P/'results/evaluation/labels.csv').set_index(['set','k'])
categories=[]; chosen={}; frames={}
for r in allrows(P):
    ident=frame_id(r); item=frame(P,ident)
    if not item:continue
    a,c,ids,v=item
    if Q[0] not in v:continue
    target=np.array([o['error_m']-a['base']['ransac']['error_m'] for o in a['single']['ransac']])
    scores=[v['integrated_gradients'],v[Q[0]],target]
    if len(ids)<3 or any(np.ptp(z)==0 or not np.isfinite(z).all() for z in scores):continue
    x,y,u=[(rankdata(z)-1)/(len(ids)-1) for z in scores]
    for j,idx in enumerate(ids):
        if abs(x[j]-y[j])>=.5 and u[j]<=.25:cat='E'
        elif max(x[j],y[j])<=.25 and u[j]>=.75:cat='F'
        else:
            agree=(x[j]>=.5)==(u[j]>=.5),(y[j]>=.5)==(u[j]>=.5)
            cat={(True,True):'A',(True,False):'B',(False,True):'C',(False,False):'D'}[agree]
        categories.append([ident,r['set'],int(idx),cat,float(target[j])])
        key=zlib.crc32(f'{ident}/{idx}/20261130'.encode())
        for group in (cat,'random'):
            if group not in chosen or key<chosen[group][0]:chosen[group]=(key,r,j)
d=pd.DataFrame(categories,columns=['frame','scene','id','category','delta_m'])
table('results/failure_cases/classifications.csv',d)
out=[]
for cat,g in d.groupby('category'):
    framecounts=d.groupby(['frame','scene']).size().rename('total').to_frame().join(g.groupby(['frame','scene']).size().rename('count')).fillna(0).reset_index()
    framecounts['share']=framecounts['count']/framecounts.total
    avg,lo,hi=ci(framecounts,'share')
    out.append(dict(category=cat,matches=len(g),frames=g.frame.nunique(),scenes=g.scene.nunique(),frame_share=avg,lo95=lo,hi95=hi))
summary=pd.DataFrame(out);table('tables/failure_case_categories.csv',summary)
with ZipFile(CONFIG['archive']) as archive:
    for group,(_,r,j) in chosen.items():
        ident=frame_id(r);a,c,ids,v=frame(P,ident);idx=int(ids[j]);truth=labels.loc[(r['set'],r['k']),['map_x','map_y']].to_numpy(float)
        mask=np.ones(len(c['p']),bool);before=geometry(c,mask,'ransac');mask[idx]=False;after=geometry(c,mask,'ransac')
        off=c['block']*256;fallback=off+256
        uav=image(archive,r['uav']);tile=crop_block(image(archive,r['region']),*c['block'])
        t=np.array([o['error_m']-a['base']['ransac']['error_m'] for o in a['single']['ransac']])
        record=dict(frame=ident,feature_id=idx,uav=r['uav'],region=r['region'],block=c['block'].tolist(),angle=int(c['angle']),truth_px=truth.tolist(),
          before_px=(fallback if before is None else before).tolist(),after_px=(fallback if after is None else after).tolist(),before_failed=before is None,after_failed=after is None,
          before_m=a['base']['ransac']['error_m'],after_m=a['single']['ransac'][j]['error_m'],delta_m=float(t[j]),importance={m:float(z[j]) for m,z in v.items()},uav_points=c['p'].tolist(),tile_points=c['q'].tolist(),inlier=c['mask'].tolist())
        save(P/f'results/failure_cases/{group}.json',record)
        f,ax=plt.subplots(2,3,figsize=(13,8));ax=ax.ravel()
        for i,(img,title) in enumerate([(uav,'Raw UAV'),(turn(uav,int(c['angle'])),'Rotated query'),(tile,'Selected tile'),(tile,'Integrated Gradients'),(tile,'Qwen 2B'),(tile,'LOO error change (m)')]):
            ax[i].imshow(img);ax[i].set_title(title);ax[i].axis('off')
        for n,(p,q) in enumerate(zip(c['p'],c['q'])):
            f.add_artist(ConnectionPatch(p,q,'data','data',axesA=ax[1],axesB=ax[2],color='cyan' if c['mask'][n] else 'gray',alpha=.25,linewidth=.5))
        for i,z in enumerate([v['integrated_gradients'],v[Q[0]],t],3):
            dots=ax[i].scatter(*c['q'][ids].T,c=z,cmap='viridis',s=18);f.colorbar(dots,ax=ax[i],shrink=.65)
            ax[i].scatter(*c['q'][idx],s=100,facecolors='none',edgecolors='red')
        for name,xy,mk in [('GT',truth,'*'),('before',record['before_px'],'+'),('after',record['after_px'],'x')]:
            ax[2].scatter(*(xy-off),label=name,marker=mk);ax[2].set_xlim(0,512);ax[2].set_ylim(512,0)
        ax[2].legend(fontsize=7);f.suptitle(f"{group} | {ident} #{idx} | {record['before_m']:.2f} → {record['after_m']:.2f} m")
        fig(f'figures/failure_case_analysis/{group}.png')
doc('reports/FAILURE_CASE_ANALYSIS.md','# 특징점별 실패 사례\n\n'+summary.to_markdown(index=False,floatfmt='.3f')+'\n\nIG와 Qwen2B의 프레임 내 중간 순위 백분위를 재추정 제거 효용과 비교했다. A 양쪽 예측 일치, B IG만, C Qwen만, D 양쪽 불일치다. E는 두 예측 간 0.5 이상 차이와 효용 하위 25%, F는 두 예측 모두 하위 25%이고 효용 상위 25%인 사례로 먼저 분리했다. 동점은 평균 순위, 상수 순위는 제외했다. 표는 이미지별 분율을 장면 단위로 재표집했다. 그림은 각 범주 및 전체에서 고정 해시로 선택했다. 블록 밖 GT는 그림 영역 밖이며 JSON에 원좌표를 기록했다. 단일점 제거의 효과에는 재추정 불안정성이 포함된다. 장면의 모호성, 반복 지형 및 시각적 설명의 원인은 이 분류만으로 확정할 수 없다.')
