#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
cat state/progress.json
test ! -f state/FINALIZATION_STATUS.json || cat state/FINALIZATION_STATUS.json
