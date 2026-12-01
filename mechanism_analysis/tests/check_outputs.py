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
