"""Build tables, figures and Korean reports from persisted experimental units."""
import csv
import warnings
from collections import Counter
from zipfile import ZipFile
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, kendalltau
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
import io
from common import *

MODEL='Qwen3-VL-2B-Instruct'
MODELS=[MODEL,'Qwen3-VL-4B-Instruct','Qwen3-VL-8B-Instruct']
def document(name,body):
    if name=='FINAL_REPORT.md' and (ROOT/'followup/manuscript.py').is_file():
        name='FINAL_REPORT_original_pipeline.md'
    with writing(ROOT/'reports'/name) as f:
        f.write(body.rstrip()+'\n')

def table(df,name,scope):
    with writing(ROOT/'tables'/f'{scope}_{name}.csv') as f:
        df.to_csv(f,index=False)

def spearman(x,y):
    if len(x)<2 or len(set(x))<2 or len(set(y))<2:
        return np.nan
    return float(spearmanr(x,y).statistic)

def frame_stats(rows,scope):
    frames=[]; people=[]; removal=[]; corr=[]; faithful=[]; costs=[]; schem=[]
    rng=np.random.default_rng(CONFIG['seed'])
    truth={(r['set'],int(r['k'])):np.array([float(r['map_x']),float(r['map_y'])])
           for r in csv.DictReader((ROOT/'results/evaluation/labels.csv').read_text().splitlines())}
    with ZipFile(CONFIG['archive']) as ar:
        for r in rows:
            ident=frame_id(r)
            path=ROOT/'results'/('ablation_'+scope)/(ident+'.json')
            if not path.exists():
                continue
            d=load(path)
            base=d['base']['ransac']
            ids=d['eligible']
            with np.load(ROOT/'results/baseline'/(ident+'.npz')) as c:
                prob=np.mean(c['confidence']) if len(c['confidence']) else np.nan
                common=dict(frame=ident,scene=r['set'])
                relative=truth[(r['set'],r['k'])]-c['block']*256
                inside=bool(np.all((relative>=0)&(relative<512)))
                with Image.open(io.BytesIO(ar.read(r['uav']))) as im:
                    brightness=float(np.asarray(im.convert('L')).mean())
                frames.append(dict(**common,matches=len(c['id']),inliers=len(ids),mean_confidence=prob,
                    luma=brightness,angle=int(c['angle']),gt_in_selected_block=inside,r1_accept=len(ids)>=15,
                    high_conf_wrong=bool(prob>=.8 and base['error_m']>20),**base))
                costs.append(dict(**common,stage='LoMa + block trials',seconds=float(c['seconds']),peak_gib=float(c['gpu_peak_bytes'])/1024**3))
            xp=ROOT/'results/xai'/(ident+'.npz')
            if xp.exists():
                with np.load(xp) as x:
                    costs.append(dict(**common,stage='XAI combined',seconds=float(x['seconds']),peak_gib=float(x['gpu_peak_bytes'])/1024**3))
            for model in MODELS:
                vp=ROOT/'results'/model/(ident+'.json')
                if not vp.exists():
                    continue
                v=load(vp)
                schem.append(dict(**common,model=model,valid=len(v['ratings']),missing=len(v['missing_ids']),
                                  generation_errors=len(v['errors']),reason_capped=v.get('reason_length_capped',0)))
                costs.append(dict(**common,stage=model,seconds=v['seconds'],peak_gib=v['gpu_peak_bytes']/1024**3))
            for m in ['fixed','ransac']:
                delta=np.array([s['error_m']-d['base'][m]['error_m'] for s in d['single'][m]])
                people.extend(dict(**common,mode=m,point=i,delta_m=z,failed=s['failed']) for i,z,s in zip(ids,delta,d['single'][m]))
                tie=rng.permutation(len(ids))
                k=max(1,int(np.ceil(len(ids)*.1)))
                actual=np.lexsort((rng.permutation(len(ids)),-delta))[:k]
                for method,values in d['values'].items():
                    vals=np.array(values)
                    rho=spearman(vals,delta)
                    tau=float(kendalltau(vals,delta).statistic) if np.isfinite(rho) else np.nan
                    # Continuous random tie priorities for each list avoid inflated overlap for identical tied ranks.
                    rank=np.lexsort((tie,-vals))[:k]
                    top=len(set(rank)&set(actual))/k if len(ids) else np.nan
                    corr.append(dict(**common,mode=m,method=method,spearman=rho,kendall_tau=tau,top10_overlap=top))
            removal.extend(dict(**common,**x) for x in d['rows'])
            fp=ROOT/'results'/('fidelity_'+scope)/(ident+'.json')
            if fp.exists():
                f=load(fp)
                faithful.extend(dict(**common,method=m,deletion_auc=c['deletion_auc'],insertion_auc=c['insertion_auc'],
                    stability=f['repeated_seed_spearman'].get(m)) for m,c in f['curves'].items())
    return [pd.DataFrame(x) for x in (frames,people,removal,corr,faithful,costs,schem)]

def bootstrap_stats(c):
    rng=np.random.default_rng(CONFIG['seed'])
    out=[]
    for (mode,method),g in c.groupby(['mode','method']):
        groups=g.groupby('scene').spearman.agg(['sum','count'])
        ix=rng.integers(0,len(groups),(1000,len(groups)))
        num=groups['sum'].to_numpy()[ix].sum(axis=1)
        den=groups['count'].to_numpy()[ix].sum(axis=1)
        bootstrap=num[den>0]/den[den>0]
        ci=np.quantile(bootstrap,[.025,.975]) if len(bootstrap) else [np.nan,np.nan]
        out.append(dict(mode=mode,method=method,n_frames=len(g),defined=int(g.spearman.count()),scenes=len(groups),
            mean_spearman=g.spearman.mean(),lo95=ci[0],hi95=ci[1],mean_kendall=g.kendall_tau.mean(),mean_top10=g.top10_overlap.mean()))
    return pd.DataFrame(out)

def paired_differences(frame_corr):
    rng=np.random.default_rng(CONFIG['seed'])
    rows=[]
    sub=frame_corr[frame_corr['mode']=='ransac']
    for xai in ('gradient_shap','integrated_gradients','occlusion'):
        for vlm in MODELS:
            pair=sub[sub.method.isin([xai,vlm])].pivot(index=['scene','frame'],columns='method',values='spearman')
            if vlm not in pair or xai not in pair:
                continue
            diff=(pair[xai]-pair[vlm]).dropna()
            if diff.empty:
                continue
            scenes=diff.groupby(level='scene').agg(['sum','count'])
            ix=rng.integers(0,len(scenes),(2000,len(scenes)))
            boot=scenes['sum'].to_numpy()[ix].sum(1)/scenes['count'].to_numpy()[ix].sum(1)
            lo,hi=np.quantile(boot,[.025,.975])
            rows.append(dict(xai=xai,vlm=vlm,frames=len(diff),scenes=len(scenes),mean_difference=diff.mean(),lo95=lo,hi95=hi))
    return pd.DataFrame(rows)

def style_fig(name,scope):
    plt.tight_layout()
    plt.savefig(ROOT/'figures'/f'{scope}_{name}.png',dpi=155,bbox_inches='tight')
    plt.close()

def render(frames,removal,corr,people,costs,rows,scope):
    fig,ax=plt.subplots(figsize=(9,5))
    sub=corr[corr['mode']=='ransac'].dropna(subset=['mean_spearman'])
    ax.barh(sub.method,sub.mean_spearman,color='#246b83')
    ax.axvline(0,color='black',lw=.8)
    ax.set_xlabel('Mean within-frame Spearman correlation with single-removal effect')
    style_fig('rank_correlation',scope)
    fig,axes=plt.subplots(1,2,figsize=(11,4),sharey=True)
    for (mode,g),ax in zip(removal.groupby('mode'),axes):
        for m,data in g.groupby('method'):
            data=data.groupby(['frame','fraction']).delta_m.mean().groupby('fraction').mean()
            ax.plot(data.index*100,data.values,marker='o',label=m)
        ax.axhline(0,color='grey',lw=.8);ax.set_title(mode);ax.set_xlabel('Inliers removed (%)')
    axes[0].set_ylabel('Mean increase in error (m)')
    axes[-1].legend(fontsize=7)
    style_fig('deletion',scope)
    grouped=costs.groupby('stage').agg(seconds=('seconds','mean'),peak_gib=('peak_gib','max'))
    grouped.plot.bar(subplots=True,layout=(1,2),figsize=(10,5),legend=False,rot=18,title=['Seconds per frame','Peak allocated GPU GiB'])
    style_fig('resources',scope)
    sample=frames.iloc[0].frame
    row=next(r for r in rows if frame_id(r)==sample)
    from imatch.geometry import turn
    with ZipFile(CONFIG['archive']) as ar, np.load(ROOT/'results/baseline'/(sample+'.npz')) as c:
        with Image.open(io.BytesIO(ar.read(row['uav']))) as src:
            im=turn(np.array(src.convert('RGB')),int(c['angle']))
        fig,axes=plt.subplots(1,4,figsize=(14,3.6))
        xpath=ROOT/'results/xai'/(sample+'.npz')
        vals={}
        if xpath.exists():
            with np.load(xpath) as x:
                vals['Integrated gradients']=x['integrated_gradients']
                vals['GradientSHAP']=x['gradient_shap']
        vp=ROOT/'results'/MODEL/(sample+'.json')
        if vp.exists():
            v=load(vp)['ratings']
            vals['Qwen importance']=[v.get(str(int(i)),{}).get('importance',np.nan) for i in c['id']]
        z=people[(people.frame==sample)&(people['mode']=='ransac')]
        v=np.full(len(c['id']),np.nan)
        v[z.point.to_numpy(int)]=z.delta_m
        vals['Single-removal effect (m)']=v
        for ax in axes:
            ax.axis('off')
        for ax,(method,values) in zip(axes,vals.items()):
            ax.imshow(im)
            sc=ax.scatter(c['p'][:,0],c['p'][:,1],c=values,cmap='viridis',s=22,edgecolors='white',linewidths=.4)
            ax.set_title(method,fontsize=10)
            fig.colorbar(sc,ax=ax,shrink=.71)
        fig.suptitle(sample)
        style_fig('point_maps',scope)

def main(scope):
    requested=scope
    if scope=='final':
        scope='full' if list((ROOT/'results/ablation_full').glob('*.json')) else 'pilot'
    rows=units(scope)
    frames,people,rem,c,faith,costs,schem=frame_stats(rows,scope)
    if frames.empty:
        document('FINAL_REPORT.md','# 부분 완료\n\n채점 가능한 결과가 없다. reports/STATUS.md와 logs/master.log를 참조한다.')
        return
    summary=bootstrap_stats(c)
    paired=paired_differences(c)
    table(paired,'paired_differences',scope)
    fidelity_summary=pd.DataFrame()
    if not faith.empty:
        fidelity_summary=faith.groupby('method',as_index=False).agg(
            frames=('frame','count'),deletion_auc=('deletion_auc','mean'),insertion_auc=('insertion_auc','mean'),
            stability=('stability','mean'),stability_frames=('stability','count'))
        table(fidelity_summary,'fidelity_summary',scope)
    for df,name in [(frames,'frames'),(people,'single_removal'),(rem,'group_removal'),(c,'frame_correlations'),
                    (summary,'correlations'),(faith,'matching_fidelity'),(costs,'resources'),(schem,'vlm_schema')]:
        table(df,name,scope)
    # Average random repetitions per frame before summarizing group effects.
    grouped=rem.groupby(['mode','method','frame','fraction'],as_index=False).agg(
        delta_m=('delta_m','mean'),squared_error=('error_m',lambda v:float(np.mean(v**2))),
        failure_rate=('failed','mean'))
    grouped=grouped.groupby(['mode','method','fraction'],as_index=False).agg(
        delta_m=('delta_m','mean'),mse=('squared_error','mean'),failure_rate=('failure_rate','mean'),frames=('frame','nunique'))
    grouped['rmse_m']=np.sqrt(grouped.mse)
    table(grouped,'removal_summary',scope)
    render(frames,rem,summary,people,costs,rows,scope)
    n=len(frames)
    rmse=np.sqrt((frames.error_m**2).mean())
    acc={t:100*((~frames.failed)&(frames.error_m<=t)).mean() for t in (5,10,20)}
    by_block=frames.groupby('gt_in_selected_block',as_index=False).agg(frames=('frame','count'),
        median_m=('error_m','median'),rmse_m=('error_m',lambda x:float(np.sqrt(np.mean(x*x)))),
        solver_failures=('failed','sum'))
    table(by_block,'candidate_coverage',scope)
    conditional=[]
    contrasts=[]
    for inside,g in frames.groupby('gt_in_selected_block'):
        subset=c[c.frame.isin(g.frame)]
        conditional.append(bootstrap_stats(subset).assign(gt_in_selected_block=inside))
        contrasts.append(paired_differences(subset).assign(gt_in_selected_block=inside))
    table(pd.concat(conditional,ignore_index=True),'conditional_rank_correlations',scope)
    table(pd.concat(contrasts,ignore_index=True),'conditional_paired_differences',scope)
    tag='파일럿' if scope=='pilot' else '본실험 처리분'
    principal=(f'{tag} {n}장, {frames.scene.nunique()}구간에서 대응점 {frames.matches.sum():,}개 중 '
               f'inlier는 {frames.inliers.sum():,}개였다. 위치 RMSE는 {rmse:.2f} m, 위치 계산 실패는 '
               f'{frames.failed.sum()}장({100*frames.failed.mean():.1f}%)이었다. '
               f'오차 중앙값은 {frames.error_m.median():.2f} m였다. 5·10·20 m 이내 정확도는 각각 {acc[5]:.1f}%, {acc[10]:.1f}%, {acc[20]:.1f}%였다.')
    comp=summary[summary['mode']=='ransac'][['method','defined','mean_spearman','lo95','hi95','mean_kendall','mean_top10']]
    comparison=comp.to_markdown(index=False,floatfmt='.3f')
    valnote=(f"Qwen 유효 JSON {int(schem.valid.sum()):,}개, 최종 누락 ID {int(schem.missing.sum()):,}개, "
             f"현 조건의 형식·ID 오류 시도 {int(schem.generation_errors.sum()):,}회." if not schem.empty else 'Qwen 채점 결과 대기.')
    limitation='항법 기여도와 항법 실패율은 독립 출발점·이동량 부재로 계산할 수 없다.'
    notes=(f'# 연구 결과\n\n{principal}\n\n{valnote}\n\n'
           '아래 값은 각 프레임의 원본 inlier에서 한 점을 제거하고 MAGSAC++를 다시 실행했을 때의 오차 변화와 순위의 관계다. '
           'defined는 상관이 정의된 프레임 수다. 구간 재표집 95% 구간은 특히 구간 수가 적을 때 불안정하다.\n\n'
           +comparison+'\n\n같은 프레임에서 비교한 평균 Spearman 차이(XAI에서 VLM을 뺀 값)와 구간 재표집 95% 구간은 아래와 같다.\n\n'
           +paired.to_markdown(index=False,floatfmt='.3f')+'\n\n'+limitation)
    if not fidelity_summary.empty:
        notes+='\n\n## 원 매칭 점수에 대한 설명 충실도\n\n삭제 AUC가 낮으면 상위 특징점을 가렸을 때 원 매칭 점수가 크게 떨어졌다. 삽입 AUC가 높으면 상위 특징점을 복원할 때 점수가 빠르게 돌아왔다. stability는 GradientSHAP의 seed를 바꿨을 때의 순위 상관이다.\n\n'+fidelity_summary.to_markdown(index=False,floatfmt='.3f')
    coverage=f'{n}/{len(rows)}장에 위치 지표가 있고, 매칭 충실도는 {faith.frame.nunique() if not faith.empty else 0}/{len(rows)}장에서 산출했다.'
    notes+='\n\n'+coverage
    contained=int(frames.gt_in_selected_block.sum())
    notes+=f'\n\n## 지도 후보의 범위\n\n영상으로 선택한 블록 안에 정답 위치가 들어간 프레임은 {contained}/{n}장({100*contained/n:.1f}%)이다. 이 검사는 후보 선택이 끝난 뒤 평가용 좌표로 수행했다. 전체 오차에는 후보 블록 선택의 영향도 포함된다.\n\n'+by_block.to_markdown(index=False,floatfmt='.2f')
    accepted=frames[frames.r1_accept]
    notes+=f'\n\n원본 R1의 수락 기준(inlier 15개 이상)에 해당하는 {len(accepted)}장 중 {int((accepted.error_m>20).sum())}장에서 위치 오차가 20 m를 넘었다. 후보가 정답 위치를 포함한 경우와 벗어난 경우의 순위 상관은 tables/{scope}_conditional_rank_correlations.csv에 있다. 이 층화 비교는 전체 결과를 본 뒤 추가한 탐색 분석이다.'
    document('RESEARCH_FINDINGS.md',notes)
    document('FINAL_REPORT.md',f'# XAI와 Local VLM의 특징점 중요도 비교\n\n{clock_time()} · {tag}\n\n'+notes.split('\n\n',1)[1]+
        f'\n\n삭제 실험과 단일 제거 결과는 tables/{scope}_removal_summary.csv, tables/{scope}_single_removal.csv에 있다. '
        '점 단위 중요도, 순위 상관, 제거 효과, 자원 그림은 figures에 저장했다. 측정 범위와 재현 조건은 METHODOLOGY.md와 LIMITATIONS.md에 기록했다.')
    document('PAPER_DRAFT.md',f'# UAV 영상과 지역 지도 사이의 특징점 중요도 비교\n\n## 초록\n\n{principal} '
        '동결된 LoMa-B 매칭 점수의 descriptor gradient와 Qwen의 영상 판단을 같은 대응점 ID에서 비교했다. '
        '연구 결과는 주어진 지역 지도 안에서의 단일 영상 위치 추정에 한정된다.\n\n## 방법\n\n원본 매처의 4방향 회전·MAGSAC++를 고정했다. '
        '점별 중요도를 단일 제거와 집합 제거의 미터 오차 변화로 평가했다. 실패 시 블록 중심 대체 규칙을 적용했다. '
        '방법별 원본 매칭 점수 충실도는 별도의 descriptor 삭제·삽입 AUC로 평가했다.\n\n## 결과\n\n'
        +comparison+'\n\n'+valnote+'\n\n'+coverage+'\n\n## 한계\n\n'+limitation+' 기존 GPS 유래 재생기의 수치와는 입력 조건이 다르다.')
    stats=costs.groupby('stage').agg(frames=('frame','count'),seconds=('seconds','sum'),max_allocated_gib=('peak_gib','max'))
    state=load(ROOT/'state/progress.json') if (ROOT/'state/progress.json').exists() else {}
    resource=state.get('resources',{})
    document('RESOURCE_USAGE.md','# 자원 측정\n\n'+stats.to_markdown(floatfmt='.2f')+
        f"\n\n초 단위 합산은 기록된 프레임 연산 시간이다. 모델 로드, SIFT 구간 지도 색인 생성과 보고서 작성은 제외한다. "
        f"최근 측정 연구 폴더 {resource.get('bytes_used',0)/1024**3:.2f} GiB, 남은 사용자 할당량 {resource.get('quota_free_bytes',0)/1024**3:.2f} GiB. "
        'GPU 메모리는 PyTorch 할당 피크다.')
    history=ROOT/'state/checkpoints/Qwen3-VL-2B-Instruct'
    old_errors=sum(len(load(p).get('errors',[])) for p in history.glob('*.json'))
    document('ERROR_REPORT.md','# 오류와 미측정 조건\n\n'+valnote+
        f' 다중 ID 자유 JSON 예비 조건에서 기록한 오류는 {old_errors}회다. 원문은 state/checkpoints에 보존했다. '
        '수정한 per_id_json_v2 조건에서는 같은 이미지 쌍에 표시된 단일 ID를 질의하고 JSON 문법을 제약했다. '
        'ID와 네 점수, 근거 어휘는 모델이 선택한다. 응답 길이가 제한돼 근거가 잘릴 수 있다. '
        '문법 검사는 시각적 판단의 사실성을 검증하지 않는다.\n\n'
        '초기 좌표 형변환 오류와 descriptor 메모리 배열 차이는 수정 후 원본 inlier·위치·점수를 다시 대조했다. '
        '개별 실패의 traceback은 logs에 있다. '+limitation+' Grad-CAM은 매칭 점수에서 공간 합성곱층으로 이어지는 gradient가 없어 제외했다.')
    lum=frames.assign(luma_group=pd.qcut(frames.luma,3,labels=['low','middle','high'],duplicates='raise'))
    env=lum.groupby('luma_group',observed=True).agg(frames=('frame','size'),rmse_m=('error_m',lambda a:float(np.sqrt(np.mean(a*a)))),
        high_conf_wrong=('high_conf_wrong','sum')).reset_index()
    table(env,'observed_luminance',scope)
    env.plot.bar(x='luma_group',y='rmse_m',legend=False,color='#447d88',rot=0)
    plt.ylabel('Localization RMSE (m)');plt.xlabel('Observed image luminance tertile')
    style_fig('observed_luminance',scope)
    print(principal,flush=True)
if __name__=='__main__':
    main(sys.argv[1])
