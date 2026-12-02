"""Additional read-only audits of optional historical files and reported claims."""
import csv
import json
import sys
import platform
import shutil
import importlib.metadata as metadata
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd
import psutil
import torch
from src.data_adapter import HOME,ROOT,ROOTS,atomic,load_json,inputs,read_frame
def main():
    summary=[]; bad=[]
    for tag,root in ROOTS.items():
        for folder in ['gradcam','xai','overlap_occlusion','fidelity_full','Qwen3-VL-2B-Instruct','Qwen3-VL-4B-Instruct','Qwen3-VL-8B-Instruct','ablation_full']:
            folderpath=(ROOT/'block_control/gradcam'/('selected' if tag=='selected' else 'expanded')) if folder=='gradcam' else root/'results'/folder
            counts=Counter()
            for frame in inputs(root):
                path=folderpath/(frame+('.npz' if folder in ['gradcam','xai','overlap_occlusion'] else '.json'))
                if not path.exists():
                    counts['missing']+=1;continue
                try:
                    if path.suffix=='.json':
                        data=load_json(path)
                        if folder.startswith('Qwen'):
                            ratings=data['ratings']
                            assert all(np.isfinite(float(x['importance'])) for x in ratings.values())
                        elif folder=='ablation_full':
                            assert data['frame']==frame
                    else:
                        with np.load(path,allow_pickle=False) as z, np.load(root/'results/baseline'/(frame+'.npz'),allow_pickle=False) as base:
                            assert np.array_equal(z['id'],base['id'])
                            for key in set(z.files)&{'scores','occlusion','integrated_gradients','gradient_shap'}:
                                assert z[key].shape==base['id'].shape
                                counts['nonfinite_values']+=int((~np.isfinite(z[key])).sum())
                    counts['readable']+=1
                except Exception as ex:
                    counts['unreadable']+=1;bad.append([tag,folder,frame,type(ex).__name__])
            summary.append(dict(condition=tag,source=folder,**counts))
    # NPY is not required by the geometric cache. Inspect it if present in the scoped result trees.
    for tag,root in ROOTS.items():
        files=list((root/'results').rglob('*.npy'))
        for path in files:
            try:
                with path.open('rb') as f:
                    arr=np.load(f,allow_pickle=False)
                    if np.issubdtype(arr.dtype,np.number):
                        assert np.isfinite(arr).all()
            except Exception as exc:
                bad.append([tag,'npy',path.name,type(exc).__name__])
        summary.append(dict(condition=tag,source='standalone NPY',present=len(files)))
    optional=pd.DataFrame(summary).fillna(0)
    atomic(HOME/'tables/optional_cache_audit.csv',optional.to_csv(index=False))
    atomic(HOME/'state/optional_errors.csv',pd.DataFrame(bad,columns=['condition','source','frame','error']).to_csv(index=False))
    previous=pd.read_csv(ROOT/'mechanism_analysis/tables/alternative_utility_metrics.csv')
    vals=previous.query("condition=='A' and measure=='rho' and method=='integrated_gradients'").set_index('target')['mean']
    h=pd.read_csv(ROOT/'mechanism_analysis/tables/hypothesis_evaluation.csv')
    match=pd.read_csv(ROOT/'mechanism_analysis/tables/matching_localization_relationship.csv').iloc[0]
    f=pd.read_csv(ROOT/'tables/full_frames.csv')
    block=f.groupby('gt_in_selected_block').error_m.agg(['size',lambda x:np.sqrt(np.mean(x*x))])
    audit=pd.read_csv(ROOT/'mechanism_analysis/tables/coordinate_validation.csv')
    note=f"# Replication of historical summaries\n\nThe V2 tables give IG correlations of {vals['matching']:.6f} with matching utility and {vals['signed']:.6f} with signed position utility. Correlation between utilities is {match['mean']:.6f}. Same-frame contrasts and historical CIs follow.\n\n"+h.to_markdown(index=False)+'\n\n'+block.to_markdown()+'\n\n'+audit.to_markdown(index=False)
    atomic(HOME/'reports/PREVIOUS_FINDINGS.md',note)
    status='PARTIALLY_READY for optional historical comparisons' if bad else 'Optional arrays inspected'
    atomic(HOME/'reports/OPTIONAL_DATA_AUDIT.md','# Optional cache coverage\n\n'+status+'. Full geometry readiness is reported independently.\n\n'+optional.to_markdown(index=False))
    packages={p:metadata.version(p) for p in ['torch','numpy','opencv-python','scipy','pandas','matplotlib','pytest','psutil']}
    env=f"# Local environment\n\nWindows {platform.release()}, Python {platform.python_version()}, {psutil.cpu_count(logical=False)} physical cores, {psutil.cpu_count()} logical CPUs, {psutil.virtual_memory().total/2**30:.2f} GiB RAM, {shutil.disk_usage(HOME).free/2**30:.2f} GiB free on the research volume at audit. One experiment process, one BLAS/OpenMP/OpenCV/Torch compute thread. CPU torch build {torch.__version__}, CUDA build {torch.version.cuda}. Native venv in the research root.\n\n"+pd.Series(packages,name='installed').to_markdown()
    atomic(HOME/'reports/LOCAL_ENVIRONMENT.md',env)
if __name__=='__main__':
    main()
