"""Complete the reproducibility and interpretation sections using the aggregate estimates."""
from pathlib import Path
import pandas as pd
M=Path(__file__).resolve().parents[1]
P=M.parent
def section(path,title,body):
    heading='\n\n## '+title+'\n'
    path.write_text(path.read_text().split(heading)[0].rstrip()+heading+'\n'+body.strip()+'\n')
def write():
    tables=M/'tables'
    results=pd.read_csv(tables/'alternative_utility_metrics.csv')
    ig=results.query("condition=='A' and method=='integrated_gradients' and measure=='rho'")[['target','mean','lo95','hi95','n']].to_markdown(index=False,floatfmt='.4f')
    tile=pd.read_csv(tables/'paired_tile_mechanism.csv').query("method=='integrated_gradients'").iloc[0]
    kr=f'같은 영상에서 Oracle 블록을 쓰면 IG의 위치 효용 상관은 원래 블록 대비 평균 {tile["mean"]:.3f} 변했다(95% CI {tile.lo95:.3f}~{tile.hi95:.3f}, n={tile.n}). 이 비교로 블록 선택이 중요도 순위를 일관되게 회복시킨다고 결론짓기 어렵다. 2B·4B·8B의 영상 내 동점률은 각각 38.8%, 45.9%, 67.6%였다. 동점은 순위의 구분 가능성을 제한했지만, IG를 5단계로 줄이는 통제에서는 평균 상관 저하를 확인하지 못했다. 기하 재추정과 위치 효용은 관련됐고, 공간 밀도만으로 단일점 기여도를 설명하기 어려웠다.'
    en=f'In paired images, replacing the selected block with an oracle changed IG correlation by {tile["mean"]:.3f} (95% CI {tile.lo95:.3f} to {tile.hi95:.3f}, n={tile.n}). Across the original blocks, 2B, 4B and 8B had within-image tie rates of 38.8%, 45.9% and 67.6%. Ties limited score resolution, but five-bin IG quantization did not establish a reduction in mean correlation. Inlier turnover was associated with absolute error change. Spatial density gave little evidence of explaining single-point utility.'
    for lang,detail in [('KR',kr),('EN',en)]:
        path=P/f'reports/PAPER_DRAFT_{lang}_V2.md'
        s=path.read_text()
        pos=s.index('## 9.')
        s=s[:pos]+detail+'\n\n'+ig+'\n\n'+s[pos:]
        path.write_text(s)
    r=M/'reports'
    section(r/'FINAL_MECHANISM_REPORT.md','평가 기준과 지도 블록',ig+'\n\n'+kr+'\n\n30% 제거의 평균 짝차이 신뢰구간은 장면 bootstrap으로 구했다. Holm 보정 p값은 장면별 차이의 부호순위 검정으로, 평균의 검정과 추정 대상이 다르다. 선택 사항인 새 그룹 귀속 순위 학습은 수행하지 않았다.')
    section(P/'README.md','Research motivation and reproduction',en+'\n\nThe study tests six hypotheses covering target choice, geometric refitting, redundancy, interaction, score ties and alternative localization metrics. The pair/group controls reuse the same 200 frames in each tile condition. Distance nonlinearity and refitting both contribute to the measured departures from additivity. The analysis does not separate their causal shares.\n\nWith the original private caches, iMatch environment and data layout restored, run `bash mechanism_analysis/run_autonomous.sh` from the study root. Inspect `mechanism_analysis/state/progress.json`. On the analysis server, `.venv/bin/python mechanism_analysis/tests/check_outputs.py` validates the generated outputs. The public repository includes aggregate CSVs, plots and methods. Replaying interventions requires the private caches.')
    steps=[('기존 실험 타당성','metric_validation.csv'),('평가 기준과 목표 불일치','alternative_utility_metrics.csv'),('기하 추정 단계','group_stage_sensitivity.csv'),('중복성','redundancy_utility_relationship.csv'),('특징점 상호작용','pairwise_interaction.csv'),('VLM 점수 분해능','vlm_score_resolution.csv'),('불일치 통합 분석','multivariable_analysis.csv'),('지도 블록 비교','paired_tile_mechanism.csv'),('통계','hypothesis_evaluation.csv')]
    lines=[f'| {i} | COMPLETED | [집계표](../tables/{n}) |' for i,n in steps]
    for name,location in [('그림 생성','../figures'),('선행 연구','RELATED_WORK_EXTENSION.md'),('국문 원고','../../reports/PAPER_DRAFT_KR_V2.md'),('영문 원고','../../reports/PAPER_DRAFT_EN_V2.md'),('README','../../README.md')]:
        lines.append(f'| {name} | COMPLETED | [산출물]({location}) |')
    (r/'RESEARCH_CHECKLIST.md').write_text('# 후속 연구 체크리스트\n\n| 작업 | 상태 | 근거 |\n|---|---|---|\n'+'\n'.join(lines)+'\n\nGit commit, push, 원격 해시 대조의 최종 상태는 서버의 state/FINALIZATION_STATUS.json 및 reports/GIT_PUBLICATION_REPORT.md에 기록한다.\n')
