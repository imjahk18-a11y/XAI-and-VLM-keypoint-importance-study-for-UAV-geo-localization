#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
exec tmux new-session -d -s imatch_xai_vlm_mechanism -c "$PWD" 'exec ../.venv/bin/python -u run_pipeline.py >> logs/master.log 2>&1'
