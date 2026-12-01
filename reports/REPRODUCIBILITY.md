# 재현 정보

연구 루트는 project root다. 원본 ZIP과 저장소 사본은 그대로 유지한다. 실행 환경은 .venv, 데이터 체크섬·모델 해시·환경 측정은 results/audit.json, results/weights.json, results/preflight.json에 있다. 설정은 configs/autonomous.yaml에 있다. Torch 2.6.0+cu124의 동작을 서버 드라이버에서 검사했다. 원본 저장소의 별도 실험과 PyTorch 버전 및 GPU가 다르다.

| 단계 | 원본 파일·함수 |
|---|---|
| 특징 추출과 매칭 | vendor/trone-imatch/imatch/matchers.py:15 VisMatch 및 vismatch 1.4.0의 LoMaMatcher._forward |
| 회전·선택 | vendor/trone-imatch/imatch/pipeline.py:18 localize |
| inlier·위치 | vendor/trone-imatch/imatch/geometry.py:39 magsac 및 48 pose_from_homography |
| 지도 격자 | vendor/trone-imatch/imatch/blocks.py:21 crop_block |
| 항법 정책 | vendor/trone-imatch/imatch/nav.py:69 MatchLoc 및 114 Research |
| GPS 사용 | vendor/trone-imatch/imatch/replay.py:54 replay_one, export_visloc.py의 block_of(Xs, Ys, N_BLOCK) |

고정 커밋은 55f57f9691ae0b672f06b9d751cc16f274e088ed다. 공식 LoMa-B, DaD 및 DINOv2 체크포인트는 원본 팀의 SHA-256과 대조했다. Qwen2B 리비전은 89644892e4d85e24eaac8bacfd4f463576704203이며 다운로드 중 Git 또는 LFS 객체 해시를 확인했다. 공개 모델을 로컬에서 실행한다.

`./run_autonomous.sh`는 독립 tmux 세션을 시작한다. `./monitor_status.sh`는 현재 상태를 표시한다. `./stop_pipeline.sh`는 확인된 해당 작업에만 중단 신호를 보낸다. `./resume_pipeline.sh`는 같은 코드·설정의 완료 단계와 원자적으로 저장된 프레임 파일을 재사용한다. 개별 스크립트는 연구 루트에서 .venv/bin/python으로 실행한다. 원본 사전 생성 블록과 GPS 파생 VIO는 입력에서 제외했다.

4B·8B용 로더는 공식 리비전의 설정 파일과 토크나이저만 디스크에 두고, safetensors 텐서를 RAM을 거쳐 GPU에 읽는다. 각 shard의 SHA-256과 전체 키·크기를 검증한 다음 로컬 추론을 시작한다. 외부로 영상이나 프롬프트를 보내지 않는다. 8B 본실험 여부는 24장 실측 처리량과 남은 시간으로 정한다. 모델별 실제 실행은 results의 *_loaded.json과 프레임 결과를 확인한다.


## 후속 실험

followup/sample.py의 seed 20261130과 expanded/results/oracle_inputs.json의 순서를 사용한다. 모델과 해시는 tables/model_identity.csv에 기록했다. followup/runner.py의 oracle·analysis 창이 각 단계 결과를 원자적으로 저장한다. scene bootstrap 1,000회, 삭제 순위 30회다. tables/absolute_importance_metrics.csv는 원본 results/ablation_full와 block_control/expanded/results/ablation_full에서 재생성할 수 있다.
