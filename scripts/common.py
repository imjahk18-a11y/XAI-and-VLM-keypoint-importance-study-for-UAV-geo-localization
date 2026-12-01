from pathlib import Path
import contextlib
import json
import os
import sys
import tempfile
import time
import yaml

PROJECT = Path(__file__).resolve().parents[1]
EXPANDED = os.environ.get('IMATCH_EXPERIMENT')=='expanded_oracle'
ORACLE = EXPANDED or os.environ.get('IMATCH_EXPERIMENT')=='block_control'
ROOT = PROJECT/'block_control/oracle' if ORACLE else PROJECT
if EXPANDED:
    ROOT = PROJECT/'block_control/expanded'
CONFIG = yaml.safe_load((PROJECT/'configs/autonomous.yaml').read_text())
REPO = PROJECT/'vendor/trone-imatch'
sys.path.insert(0, str(REPO))
os.environ.setdefault('TORCH_HOME', str(PROJECT/'weights/torch'))
os.environ.setdefault('HF_HOME', str(PROJECT/'weights/hf'))
os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'state/matplotlib'))
os.environ.setdefault('CUDA_VISIBLE_DEVICES', '0')

@contextlib.contextmanager
def writing(path, binary=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.'+path.name)
    try:
        with os.fdopen(fd, 'wb' if binary else 'w') as f:
            yield f
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)

def save(path, obj):
    with writing(path) as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)

def load(path):
    return json.loads(Path(path).read_text())

def units(scope):
    if ORACLE:
        rows=load(ROOT/'results/oracle_inputs.json')
        if EXPANDED and os.environ.get('ORACLE_LIMIT'):
            rows=rows[:int(os.environ['ORACLE_LIMIT'])]
        return rows[:1] if os.environ.get('BLOCK_CONTROL_BATCH')=='smoke' else rows
    rows=load(ROOT/f'results/{scope}_inputs.json')
    if scope=='full' and os.environ.get('RESEARCH_PILOT_OVERLAP')=='1':
        return units('pilot')
    if scope=='full' and os.environ.get('RESEARCH_SEGMENT'):
        rows=[r for r in rows if r['set']==os.environ['RESEARCH_SEGMENT']]
    return rows

def frame_id(row):
    return f"{row['set']}_k{row['k']:03d}"

def directory(stage):
    d = ROOT/'results'/stage
    d.mkdir(exist_ok=True,parents=True)
    return d

def pulse(stage, unit):
    save(ROOT/'state/checkpoints/latest.json',dict(stage=stage,unit=unit,updated=time.time()))
    print(stage,unit,flush=True)

def clock_time():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds')
