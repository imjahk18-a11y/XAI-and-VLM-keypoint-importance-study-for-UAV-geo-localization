import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
import subprocess
import sys
import pandas as pd
from analyze_results import T,records,summarize,table
from src.data_adapter import HOME,ROOT,save,load_json,atomic
from plot_results import draw
from write_manuscript import manuscripts

def main():
    raw,frozen=records()
    if not (HOME/'reports/OPTIONAL_DATA_AUDIT.md').exists():
        subprocess.run([sys.executable,str(HOME/'validate_archive.py')],check=True)
    if not (T/'standalone_runtime.csv').exists():
        subprocess.run([sys.executable,str(HOME/'supplement.py')],check=True)
    if not (T/'geometry_verification.csv').exists():
        subprocess.run([sys.executable,str(HOME/'verify_geometry.py')],check=True)
    output=summarize(raw,frozen)
    pred,at,accuracy,stats,curve,usage,master,tune=output
    stand=pd.read_csv(T/'standalone_runtime.csv').set_index('method')
    master=master.loc[master.method!='confidence'].copy()
    if 'grad_cam' not in set(master.method):
        master=pd.concat([master,pd.DataFrame([dict(method='grad_cam',valid=0)])],ignore_index=True)
    master['pilot_standalone_ms']=master.method.map(stand.mean_ms)
    table('FINAL_MASTER_RESULTS',master)
    timing=[dict(condition=c,split=r['split'],method=k,seconds=v) for c,r in raw for k,v in r['timing'].items() if k!='Jacobian']
    df=pd.DataFrame(timing).groupby(['condition','split','method']).seconds.agg(['count','mean','median']).reset_index()
    table('attribution_runtime',df)
    draw(*output,frozen['method'])
    manuscripts(output,frozen)
    for name in ['data_availability','optional_cache_audit','gradient_validation','literature_comparison']:
        table(name,pd.read_csv(T/(name+'.csv')))
    for name in ['baseline_reproduction','cache_validation']:
        # These full per-frame validation tables remain private.
        table(name,pd.read_csv(T/(name+'.csv')))
    for path in T.glob('*.csv'):
        content=path.read_bytes()
        if b'\r\r\n' in content:
            path.write_bytes(content.replace(b'\r\r\n',b'\r\n'))
    status=HOME/'state/FINALIZATION_STATUS.json'
    previous=load_json(status) if status.exists() else {}
    save(status,dict(previous,research='LOCIG_RESEARCH_COMPLETED',outcome='NO_IMPROVEMENT',publication=previous.get('publication','LOCAL_ONLY'),original_frames=1112,oracle_frames=200))
if __name__=='__main__':
    main()
