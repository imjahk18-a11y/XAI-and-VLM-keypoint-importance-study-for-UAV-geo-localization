"""Frame-level contributions and scene-cluster uncertainty for block-selection controls."""
from pathlib import Path
import csv
import hashlib
import os
import sys
import zlib
import numpy as np
import pandas as pd
from scipy.stats import rankdata,kendalltau
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import PROJECT,CONFIG,load,save,writing,frame_id,clock_time
from ablation import geometry

HERE=PROJECT/'block_control'
ORACLE=HERE/'oracle'
Q2='Qwen3-VL-2B-Instruct';Q4='Qwen3-VL-4B-Instruct'
METHODS=['gradient_shap','integrated_gradients','grad_cam',Q2,Q4,'confidence','leverage','random']
MODES=['fixed','ransac']
FRACTIONS=CONFIG['full_fractions']
COLUMNS=['frame','scene','condition','mode','method','fraction','spearman','kendall_tau','top10_overlap','delta_m','failure_rate','n_points']

def ranked(x,y,tie,truth_tie):
    n=len(x)
    if not n:return [np.nan]*3
    k=max(1,int(np.ceil(.1*n)))
    a=np.lexsort((tie,-x))[:k];b=np.lexsort((truth_tie,-y))[:k]
    top=len(set(a)&set(b))/k
    if n<2 or np.ptp(x)==0 or np.ptp(y)==0:return [np.nan,np.nan,top]
    return [float(np.corrcoef(rankdata(x),rankdata(y))[0,1]),float(kendalltau(x,y).statistic),top]

def cached_frame(root,tag,row,truth):
    ident=frame_id(row)
    ab=root/'results/ablation_full'/(ident+'.json')
    if not ab.exists():return [],None
    cam=HERE/'gradcam'/tag/(ident+'.npz')
    extra=root/'results'/Q4/(ident+'.json')
    stamp=[p.stat().st_mtime_ns if p.exists() else 0 for p in (ab,cam,extra)]
    cached=HERE/'frame_stats'/tag/(ident+'.json')
    if cached.exists():
        saved=load(cached)
        if saved['stamp']==stamp:return saved['rows'],saved['meta']
    d=load(ab)
    with np.load(root/'results/baseline'/(ident+'.npz')) as f:
        c={k:f[k] for k in ['block','angle','p','q','mask','id']}
    ids=np.asarray(d['eligible'],int)
    inside=bool(np.all((truth-256*c['block']>=0)&(truth-256*c['block']<512)))
    if tag=='oracle' and not inside:raise ValueError('invalid Oracle block')
    rng=np.random.default_rng(CONFIG['seed']+zlib.crc32(ident.encode()))
    tie=rng.permutation(len(ids)); rand=[rng.permutation(len(ids)) for _ in range(3)]
    truth_tie=rng.permutation(len(ids))
    vals={m:[np.asarray(v)] for m,v in d['values'].items() if m in METHODS}
    vals['random']=[-np.argsort(seq).astype(float) for seq in rand]
    if cam.exists():
        with np.load(cam) as f:
            assert np.array_equal(f['id'],c['id'])
            vals['grad_cam']=[f['scores'][ids]]
    if Q4 not in vals and extra.exists():
        scores=load(extra)['ratings']
        if all(str(i) in scores for i in ids):vals[Q4]=[np.array([scores[str(i)]['importance'] for i in ids])]
    groups={}
    for r in d['rows']:
        groups.setdefault((r['mode'],r['method'],r['fraction']),[]).append(r)
    outputs=[]
    def add(mode,method,fraction,metrics):
        outputs.append([ident,row['set'],tag,mode,method,fraction,*[float(v) if np.isfinite(v) else None for v in metrics],len(ids)])
    for mode in MODES:
        delta=np.asarray([r['error_m']-d['base'][mode]['error_m'] for r in d['single'][mode]])
        for m,vs in vals.items():
            rank=np.asarray([ranked(v,delta,tie,truth_tie) for v in vs])
            means=[np.mean(col[np.isfinite(col)]) if np.isfinite(col).any() else np.nan for col in rank.T]
            add(mode,m,0,[*means,np.nan,np.nan])
            for frac in FRACTIONS:
                measured=groups.get((mode,m,frac))
                if measured is None:
                    measured=[]
                    for v in vs:
                        n=min(len(ids),max(1,int(np.ceil(len(ids)*frac))))
                        remove=ids[np.lexsort((tie,-v))[:n]]
                        mask=c['mask'].copy() if mode=='fixed' else np.ones(len(c['id']),bool)
                        mask[remove]=False
                        pos=geometry(c,mask,mode)
                        err=np.linalg.norm((c['block']*256+256 if pos is None else pos)-truth)/4
                        measured.append({'delta_m':err-d['base'][mode]['error_m'],'failed':pos is None})
                add(mode,m,frac,[np.nan,np.nan,np.nan,np.mean([r['delta_m'] for r in measured]),np.mean([r['failed'] for r in measured])])
    meta=dict(frame=ident,scene=row['set'],condition=tag,inside=inside,n_points=len(ids))
    save(cached,dict(stamp=stamp,rows=outputs,meta=meta))
    return outputs,meta

def seed(key):
    return int.from_bytes(hashlib.sha256(str(key).encode()).digest()[:4],'big')

def ci(g,value,key):
    valid=g[['scene',value]].dropna()
    if valid.empty:return (np.nan,np.nan,np.nan,0,0)
    grouped=valid.groupby('scene')[value].agg(['sum','count'])
    mean=valid[value].mean()
    if len(grouped)<2:return mean,np.nan,np.nan,len(valid),len(grouped)
    rng=np.random.default_rng(seed(key))
    ix=rng.integers(len(grouped),size=(1000,len(grouped)))
    dist=grouped['sum'].to_numpy()[ix].sum(1)/grouped['count'].to_numpy()[ix].sum(1)
    lo,hi=np.quantile(dist,[.025,.975])
    return mean,lo,hi,len(valid),len(grouped)

def write_table(name,df):
    with writing(HERE/'tables'/name) as f:df.to_csv(f,index=False)

def summaries(df,meta):
    frames=meta[meta.condition=='selected']
    hit=set(frames.loc[frames.inside,'frame'])
    primary=df[df.condition=='selected']
    strata=pd.concat([df,primary.assign(condition=np.where(primary.frame.isin(hit),'inside','outside'))])
    counts=dict(selected=len(frames),inside=len(hit),outside=len(frames)-len(hit),oracle=int((meta.condition=='oracle').sum()))
    sums=[]
    for (cond,mode,method,fraction),g in strata.groupby(['condition','mode','method','fraction']):
        metrics=['delta_m','failure_rate'] if fraction else ['spearman','kendall_tau','top10_overlap']
        for metric in metrics:
            key=(cond,mode,method,fraction,metric)
            estimate,lo,hi,n,scenes=ci(g,metric,key)
            sums.append(dict(condition=cond,mode=mode,method=method,fraction=fraction,metric=metric,estimate=estimate,
                lo95=lo,hi95=hi,n_valid=n,n_available=len(g),n_condition=counts[cond],n_scenes_valid=scenes,
                n_points=int(g.n_points.sum())))
    sums=pd.DataFrame(sums)
    write_table('condition_metrics.csv',sums)
    availability=[]
    for cond,n in counts.items():
        for m in METHODS:
            q=sums[(sums.condition==cond)&(sums.method==m)&(sums.fraction==0)&(sums['mode']=='ransac')]
            availability.append(dict(condition=cond,method=m,available_frames=int(q.n_available.max()) if len(q) else 0,
                                     scored_condition_frames=n))
    write_table('coverage.csv',pd.DataFrame(availability))
    return strata,sums,counts

def effects(strata):
    reports=[];differences=[]
    # Within-frame differences between explanation methods. The units compared across policies are frames.
    for (condition,mode,fraction),g in strata.groupby(['condition','mode','fraction']):
        for metric in (['delta_m','failure_rate'] if fraction else ['spearman','kendall_tau','top10_overlap']):
            piv=g.pivot(index=['scene','frame'],columns='method',values=metric)
            for x in METHODS[:3]:
                for v in [Q2,Q4]:
                    if x not in piv or v not in piv:continue
                    gap=(piv[x]-piv[v]).dropna().rename('gap').reset_index()
                    if gap.empty:continue
                    common=dict(mode=mode,fraction=fraction,metric=metric,xai=x,vlm=v)
                    rows=gap.assign(condition=condition,**common)
                    differences.append(rows)
                    est,lo,hi,n,ns=ci(gap,'gap',(condition,*common.values()))
                    reports.append(dict(contrast=condition,estimate=est,lo95=lo,hi95=hi,n=n,scenes=ns,**common))
    if not differences:return pd.DataFrame(reports)
    pairs=pd.concat(differences,ignore_index=True)
    for key,g in pairs.groupby(['mode','fraction','metric','xai','vlm']):
        common=dict(zip(['mode','fraction','metric','xai','vlm'],key))
        piv=g.pivot(index=['scene','frame'],columns='condition',values='gap')
        if {'oracle','selected'}<=set(piv):
            z=(piv.oracle-piv.selected).dropna().rename('gap').reset_index()
            est,lo,hi,n,ns=ci(z,'gap',('oracle_minus_selected',key))
            reports.append(dict(contrast='oracle_minus_selected_paired',estimate=est,lo95=lo,hi95=hi,n=n,scenes=ns,**common))
        if {'inside','outside'}<=set(piv):
            both=piv[['inside','outside']].dropna(how='all')
            if not both.inside.count() or not both.outside.count():continue
            grouped=both.groupby(level='scene').agg(['sum','count'])
            rng=np.random.default_rng(seed(('inside_minus_outside',key)))
            ix=rng.integers(len(grouped),size=(1000,len(grouped)))
            means=[]
            for side in ['inside','outside']:
                den=grouped[(side,'count')].to_numpy()[ix].sum(1)
                num=grouped[(side,'sum')].to_numpy()[ix].sum(1)
                means.append(np.divide(num,den,out=np.full_like(num,np.nan),where=den>0))
            boot=means[0]-means[1]
            lo,hi=np.nanquantile(boot,[.025,.975]) if len(grouped)>1 and np.isfinite(boot).any() else (np.nan,np.nan)
            reports.append(dict(contrast='inside_minus_outside',estimate=both.inside.mean()-both.outside.mean(),lo95=lo,hi95=hi,
                n=len(both),scenes=len(grouped),**common))
    return pd.DataFrame(reports)

def main():
    oracle_rows=load(ORACLE/'results/oracle_inputs.json')
    selected_rows=load(PROJECT/'results/full_inputs.json')
    plans=[('selected',PROJECT,selected_rows),('oracle',ORACLE,oracle_rows)]
    # During the smoke test, verify the spatial layer on both map choices for the same frame.
    if not os.environ.get('BLOCK_CPU_ONLY'):
        from gradcam import generate
        after_all=(HERE/'state/all_ablation.ok.json').exists()
        pending=[(root,r,HERE/'gradcam'/tag/(frame_id(r)+'.npz')) for tag,root,rows in plans
                 for r in (rows if after_all else oracle_rows[:1])]
        generate(pending)
    with (PROJECT/'results/evaluation/labels.csv').open() as f:
        labels={(r['set'],int(r['k'])):np.array([float(r['map_x']),float(r['map_y'])]) for r in csv.DictReader(f)}
    rows=[];metadata=[]
    for tag,root,units in plans:
        for row in units:
            obs,meta=cached_frame(root,tag,row,labels[row['set'],row['k']])
            if meta:
                rows+=obs;metadata.append(meta)
    df=pd.DataFrame(rows,columns=COLUMNS)
    meta=pd.DataFrame(metadata)
    write_table('frame_coverage.csv',meta)
    strata,sums,counts=summaries(df,meta)
    comp=effects(strata)
    write_table('block_selection_effects.csv',comp)
    view=comp[(comp['mode']=='ransac')&(comp.fraction==0)&(comp.metric=='spearman')&
              comp.contrast.isin(['inside_minus_outside','oracle_minus_selected_paired'])]
    lines=['# 지도 블록 선택과 특징점 중요도',f'{clock_time()} 시점의 누적 분석이다. 원 실험의 데이터·가중치·결과는 별도로 유지한다.',
        f"기존 조건 {counts['selected']}장, 정답이 블록 안에 있는 조건 {counts['inside']}장, 밖에 있는 조건 {counts['outside']}장, Oracle 통제 {counts['oracle']}/30장.",
        '원 실험에는 GPS를 사용하지 않았다. Oracle에서는 10개 비행별 3개 구간과 구간별 1개 프레임을 고정 시드로 추출했다. 정답으로 원본 격자 블록을 선택한 뒤, 매처와 설명 모델에는 동일한 방식으로 영상과 대응점을 제공했다. Oracle은 연구용 통제 조건이다.',
        '추가 실험의 Grad-CAM은 DeDoDe-G 디코더 마지막 합성곱(out_conv)의 두 영상 활성값을 원 추론에서 기록한다. 고정된 대응점의 평균 매칭 점수에서 descriptor로 미분한 뒤, 마지막 기술자 격자에 대한 덧셈과 양선형 표집의 도함수를 통해 합성곱 채널별 가중치를 구한다. ReLU 지도는 영상별 최댓값으로 정규화하고 대응점 양 끝의 값을 평균한다. 각 프레임의 원 매칭 점수와 대응점 좌표를 대조했다. 원 실험에서 UNSUPPORTED로 기록한 과거 조건은 보존했다.',
        '각 프레임에서 단일 inlier 제거에 따른 미터 오차 변화와 중요도의 Spearman, Kendall tau-b, 상위 10% 겹침을 계산했다. 동률은 고정 난수로 풀며 두 순위의 동률 우선순위는 독립이다. 무작위 순위 3회는 프레임 안에서 평균했다. 5·10·20·30·50% 제거에서는 고정 inlier 재계산과 MAGSAC++ 재실행을 구분한다. 실패 시 블록 중심 대체 오차와 별도의 실패율을 함께 집계한다.',
        '각 추정량은 프레임 평균이다. 95% 구간은 구간(scene) 단위 1,000회 백분위 부트스트랩이다. 표에는 조건 전체·방법 가용·유효 프레임 수와 유효 구간 수를 구분했다. 상수 순위의 상관과 구간이 하나뿐일 때의 신뢰구간은 결측이다. 관측 실패가 전혀 없을 때 부트스트랩 구간이 0으로 수축할 수 있다.',
        '## 지도 선택의 영향', '아래 값은 XAI와 VLM의 프레임별 상관 차이가 조건을 바꿀 때 얼마나 변했는지 나타낸다. inside_minus_outside는 같은 구간을 함께 재표집한 관찰적 층간 대비다. oracle_minus_selected_paired는 동일 영상에 두 지도 정책을 적용한 짝 비교다. 블록이 달라지면 대응점도 바뀌므로 조건 간 대응점 ID를 직접 짝짓지 않았다.',
        view.to_markdown(index=False,floatfmt='.3f') if len(view) else '짝 비교에 필요한 결과를 수집 중이다.']
    for _,r in view[(view.xai=='integrated_gradients')&(view.vlm==Q2)].iterrows():
        if np.isfinite(r.lo95):
            interpretation='0을 포함하여 차이의 방향을 확정하기 어렵다' if r.lo95<=0<=r.hi95 else '이 표본의 구간에서는 0을 포함하지 않는다'
            lines.append(f"{r.contrast}에서 IG와 2B의 상대 순위상관 변화는 {r.estimate:.3f} (95% CI {r.lo95:.3f}~{r.hi95:.3f}, n={int(r.n)})였다. {interpretation}.")
    lines+=['## 결과 파일','tables/condition_metrics.csv는 각 방법의 지표와 95% 구간, tables/block_selection_effects.csv는 방법 차이·층간 대비·짝지은 Oracle 대비, tables/coverage.csv는 방법별 가용 표본 수를 담는다. 데이터가 한 건도 없는 방법의 지표는 미측정이다. 결과는 후속 단위가 끝날 때 갱신된다.']
    with writing(HERE/'reports/BLOCK_COMPARISON.md') as f:f.write('\n\n'.join(lines)+'\n')
    save(HERE/'state/analysis.json',dict(updated=clock_time(),frames=counts,metric_rows=len(sums),contrast_rows=len(comp)))
if __name__=='__main__':main()
