from pathlib import Path
import pandas as pd
M=Path(__file__).resolve().parents[1]
stats=pd.read_csv(M/'tables/hypothesis_evaluation.csv')
assert len(stats)==6 and stats.hypothesis.is_unique
assert ((stats.n>0)&(stats.lo95<=stats.hi95)).all()
for image in (M/'figures').glob('*.png'):
    assert all(image.with_suffix(s).stat().st_size>100 for s in ['.png','.pdf','.svg'])
assert len(list((M/'figures').glob('*.png')))>=13
for lang in ('EN','KR'):
    assert (M.parent/f'reports/PAPER_DRAFT_{lang}_V2.md').stat().st_size>3000
validity=pd.read_csv(M/'tables/metric_validation.csv')
for condition,n in [('A',1112),('D',200)]:
    subset=validity[validity.condition==condition].set_index('measure')
    assert subset.loc['id_match','n']==n and subset.loc['id_match','mean']==1
    assert subset.loc['fail_mask_disagreements','mean']==0
    assert subset.loc['replay_mask_agreement','mean']==1
    assert subset.loc['base_error_residual_m','mean']<1e-6
effects=pd.read_csv(M/'tables/alternative_utility_metrics.csv')
assert set(effects.condition)==set('ABCD')
assert set(effects.measure)=={'rho','tau','top10'}
assert set(effects.target)=={'signed','absolute','displacement','matching','projection','penalty50'}
