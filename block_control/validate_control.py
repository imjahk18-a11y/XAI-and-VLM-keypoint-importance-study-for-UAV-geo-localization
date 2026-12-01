"""Validate real Oracle outputs and both main-scheduler resource branches without mutating the main run."""
import sys
import csv
import tempfile
import types
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import run_pipeline as rp
from common import PROJECT,load,save,frame_id,clock_time
here=PROJECT/'block_control'
oracle=here/'oracle'
name=frame_id(load(oracle/'results/oracle_inputs.json')[0])
Q2='Qwen3-VL-2B-Instruct';Q4='Qwen3-VL-4B-Instruct';Q8='Qwen3-VL-8B-Instruct'
with np.load(oracle/'results/baseline'/(name+'.npz')) as c:
    ids=c['id']
    for model in [Q2,Q4]:
        v=load(oracle/'results'/model/(name+'.json'))
        assert set(map(int,v['ratings']))==set(ids.tolist()) and not v['missing_ids']
    with np.load(oracle/'results/xai'/(name+'.npz')) as x:
        assert np.array_equal(x['id'],ids)
    with np.load(here/'gradcam/oracle'/(name+'.npz')) as x:
        assert np.array_equal(x['id'],ids) and np.isfinite(x['scores']).all() and np.ptp(x['scores'])>0
    modelproof=load(oracle/'results'/(Q4+'_loaded.json'))
    assert len(modelproof['shards'])==2
ab=load(oracle/'results/ablation_full'/(name+'.json'))
assert len(ab['single']['ransac'])==len(ab['eligible'])
with (here/'tables/condition_metrics.csv').open() as f:
    table=[r for r in csv.DictReader(f) if r['condition']=='oracle']
methods={'gradient_shap','integrated_gradients','grad_cam',Q2,Q4,'confidence','leverage','random'}
assert {r['method'] for r in table}==methods
for m in methods:
    rows=[r for r in table if r['method']==m]
    assert {r['metric'] for r in rows}=={'spearman','kendall_tau','top10_overlap','delta_m','failure_rate'}
    assert {float(r['fraction']) for r in rows}=={0,.05,.1,.2,.3,.5}
    assert {r['mode'] for r in rows}=={'fixed','ransac'}
assert (here/'reports/BLOCK_COMPARISON.md').is_file()
def routing(free):
    store={}
    def mark(name,status,reason=''): store[name]={'status':status}
    def stage(name,*args,**kwargs):mark(name,'COMPLETED');return True
    with tempfile.TemporaryDirectory() as td:
        test=Path(td);(test/'results').mkdir()
        for size in (4,8):
            (test/'results'/f'qwen{size}_manifest.json').write_bytes((PROJECT/'results'/f'qwen{size}_manifest.json').read_bytes())
        for typ in ('ablation_full','fidelity_full'):
            (test/'results'/typ).mkdir()
            (test/'results'/typ/'a.json').write_text('{}')
        obj=types.SimpleNamespace(stages=store,state={'navigation_reason':'no independent odometry'},mark=mark,stage=stage,guard=lambda:None)
        with patch.object(rp,'ROOT',test), patch.object(rp,'units',return_value=[{'set':'a'}]),patch.object(rp.subprocess,'check_output',return_value=str(free)):
            rp.Pipeline.run(obj)
    return store
ample=routing(47000);limited=routing(16000)
assert ample[Q4]['status']==ample[Q8]['status']=='COMPLETED'
assert limited[Q4]['status']=='COMPLETED' and limited[Q8]['status']=='SKIPPED_RESOURCE_LIMIT'
assert load(here/'state/recovery_probe.ok.json')['attempt']==2
save(here/'state/smoke_evidence.json',dict(when=clock_time(),frame=name,correspondences=len(ids),inliers=len(ab['eligible']),
    methods=sorted(methods),same_ids=True,gradcam_reference_verified=True,oracle_report=True,real_local_qwen4=True,
    simulated_resource_routes={'ample':ample[Q8]['status'],'constrained':limited[Q8]['status']},automatic_retry_resume=True))
