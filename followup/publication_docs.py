from lib import *
from paper_summary import build
from importlib.metadata import version
KR='UAV 영상 위치 추정에서 설명 가능 인공지능과 비전 언어 모델의 특징점 중요도 비교 분석'
EN='Comparative Analysis of XAI and Vision-Language Models for Keypoint Importance in UAV Visual Geo-Localization'
def generate(final=False):
    df,qs=build()
    for name in ['vlm_model_completion.csv']:
        table('tables/'+name,pd.read_csv(P/'results'/name))
    env='\n'.join(n+'=='+version(n) for n in ['numpy','pandas','scipy','matplotlib','tabulate','statsmodels','pyyaml','pillow','torch','torchvision','transformers','accelerate','vismatch','opencv-python-headless','safetensors'])
    doc('requirements.txt',env)
    subset=df[['method','A_spearman_mean','A_spearman_lo95','A_spearman_hi95','A_spearman_n_valid','D_spearman_mean']].to_markdown(index=False,floatfmt='.3f',missingval='—')
    desc='최종 수집 결과' if final else '진행 중인 실험의 중간 집계'
    body=f'# {EN}\n\n{KR}\n\n{desc}. UAV 영상과 위성 지도에서 같은 대응점에 부여한 XAI·VLM·기하 점수가 특징점 제거 후 위치 오차 변화를 얼마나 예측하는지 측정했다.\n\n## 결과\n\n'+subset+'''
    
A는 이미지 검색으로 선택한 지도, D는 정답 중심을 포함하는 연구용 Oracle 지도다. rho는 이미지별 Spearman 계수의 평균이고 CI는 장면 단위 95% 구간이다. 미측정 항목은 빈 값이다. 전체 결과와 검정은 [통합 표](tables/FINAL_MASTER_RESULTS.csv), [연구 질문](tables/research_question_summary.csv), [짝비교](tables/statistical_significance.csv)에 있다.

![공통 프레임의 위치 효용 상관](figures/xai_vlm_scatter.png)

## 실험과 평가

UAV-VisLoc에서 구성한 1,112장, 92개 구간을 평가했다. 지역 지도에서 SIFT로 최대 세 블록을 제안한 뒤 고정한 iMatch/LoMa-B와 네 방향 회전, MAGSAC++로 중심 위치를 구한다. 각 inlier의 고정 ID를 따라 IG, GradientSHAP, Grad-CAM, descriptor occlusion, Qwen과 confidence·재투영 오차·leverage·공간 분포·무작위 기준선을 비교한다. GT는 평가와 Oracle 블록 선택에만 사용한다.

각 inlier 제거 후 고정 inlier 재적합과 전체 대응점 재적합을 따로 수행한다. 상위·하위·무작위·사후 효용 순위에서 5–50%를 제거한다. 매칭 충실도 기준은 descriptor를 가렸을 때의 매칭 점수 변화다. 원본·정답 포함·미포함·Oracle 조건과 공통 프레임 결과를 비교한다. 장면 단위 1,000회 bootstrap과 Holm 보정 짝검정을 사용한다.

## 재현

실험 환경은 Linux, Python 3.11, RTX A6000 한 장이다. 실제 설치 버전은 requirements.txt, 모델 리비전과 해시는 tables/model_identity.csv에 있다. 공개된 수치에서 통합 표와 산점도를 재생성하는 CPU 명령은 프로젝트 루트에서 실행한다.

```bash
python -m pip install numpy pandas matplotlib tabulate
python followup/paper_summary.py
```

전체 추론에는 허가받은 archive.zip, 기존 iMatch 저장소의 커밋 55f57f9691ae0b672f06b9d751cc16f274e088ed, LoMa 가중치 및 Qwen 공식 리비전이 필요하다. iMatch는 vendor/trone-imatch에 별도 준비하고 configs/autonomous.yaml의 archive 경로를 로컬 파일로 설정한다. 서버에서 검증한 기존 연구 재개 진입점은 `bash resume_pipeline.sh`이다. GPU와 quota 도구, tmux 및 기존 체크포인트가 필요하다. 신규 장비에서 환경을 처음부터 재구성하는 검증은 수행하지 않았다. [iMatch](https://github.com/yijuuuun/trone-imatch) · [모델 식별표](tables/model_identity.csv)

## 해석 및 자료

동일 특징점의 매칭 점수와 실제 미터 오차를 나란히 평가하고, 잘못 선택된 블록에 의한 영향을 paired Oracle 실험으로 분리했다. 단일 매처와 자료, 프롬프트, 상호작용에 의존하는 제거 효용이 일반화를 제한한다. 연속 항법은 독립 출발점과 이동량 부재로 평가할 수 없다. 사례의 표식 언급은 의미 설명의 한계를 보여 주며, 전체 환각률은 별도 검증이 필요하다.

- 통계와 모델 비용은 tables/, figures/에 있다. Qwen 크기별 시간과 GPU 메모리는 tables/vlm_scaling_comparison.csv를 참고한다.
- 국·영문 초안, 실패 사례 해석, 재현 절차와 선행 연구 비교는 reports/에 있다.
- scripts/는 원래 실험 코드, block_control/은 블록 통제, followup/은 확장 분석을 담는다.
- 공개 묶음은 연구자 작성 코드와 공유가 허용된 집계 결과를 담는다. 데이터와 가중치, 제3자 소스의 이용과 재배포에는 각 원 제공처의 조건이 적용된다. 원본 영상이 포함된 사례 그림은 로컬 연구 자료로 보관한다.
'''
    doc('README.md',body)
    doc('reports/EXECUTIVE_SUMMARY_KR.md','# '+KR+'\n\n'+desc+'\n\n'+subset+'\n\n'+qs.to_markdown(index=False,floatfmt='.3f'))
    refs=pd.read_csv(P/'tables/related_work_comparison.csv')
    for lang,title in [('KR',KR),('EN',EN)]:
        p=P/f'reports/PAPER_DRAFT_{lang}.md'
        text=p.read_text().split('\n\n## 9. References')[0]
        text='# '+title+'\n'+text.split('\n',1)[1]
        doc(p,text+'\n\n## 9. References\n\n'+'\n\n'.join(f'- {r.authors} ({r.year}). {r.title}. {r.venue_or_version}. [{r.title}]({r.url})' for r in refs.itertuples()))
    doc('reports/PUBLICATION_CHECKLIST.md','# 게시 진행\n\nTask 10. README 및 재현 집계 생성 완료.\n\nTask 11–12. 실제 커밋 및 원격 해시 검증 상태는 reports/GIT_PUBLICATION_REPORT.md에 기록한다.')
