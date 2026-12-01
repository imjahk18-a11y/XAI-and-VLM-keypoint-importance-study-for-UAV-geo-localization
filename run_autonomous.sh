#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if tmux has-session -t '=imatch_xai_vlm' 2>/dev/null; then
    echo 'imatch_xai_vlm 세션이 이미 실행 중입니다.'
    exit 73
fi
tmux new-session -d -s imatch_xai_vlm -c "$PWD" 'export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1; exec .venv/bin/python -u run_pipeline.py >> logs/master.log 2>&1'
