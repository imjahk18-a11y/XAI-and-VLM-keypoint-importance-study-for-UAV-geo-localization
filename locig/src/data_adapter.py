"""Read only the geometric arrays needed for this study."""
import json
import os
from pathlib import Path
import numpy as np
import cv2

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parent
ROOTS = {'selected': ROOT, 'oracle': ROOT/'block_control/expanded'}
CENTER = np.array([128.,128.,1.])

def load_json(path):
    with path.open(encoding='utf-8-sig') as f:
        return json.load(f)

def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + '.' + str(os.getpid()) + '.tmp')
    part.write_text(content,encoding='utf-8')
    os.replace(part,path)

def save(path, obj):
    atomic(path,json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))

def read_frame(root, frame):
    with np.load(root/'results/baseline'/(frame+'.npz'),allow_pickle=False) as z:
        return {k:z[k] for k in ['p','q','H','confidence','mask','id','block','angle','i','j']}

def projected(h):
    if h is None or not np.isfinite(h).all():
        return None
    v=h@CENTER
    if abs(v[2])<1e-8:
        return None
    return v[:2]/v[2]/4

def magsac(p,q):
    if len(p)<4:
        return None,np.zeros(len(p),bool)
    try:
        h,m=cv2.findHomography(p,q,cv2.USAC_MAGSAC,3.,maxIters=2000,confidence=.995)
    except cv2.error:
        h,m=None,None
    return h,m.ravel().astype(bool) if m is not None else np.zeros(len(p),bool)

def inputs(root):
    filename='full_inputs.json' if root==ROOT else 'oracle_inputs.json'
    rows=load_json(root/'results'/filename)
    return {f"{r['set']}_k{r['k']:03d}":r['set'] for r in rows}
