"""Detached add-on supervisor, sharing GPU 0 and the original resource deadline."""
import fcntl
import signal
import subprocess
import sys
import traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_pipeline import resources, GIB
from common import ROOT, CONFIG, clock_time, save, load, writing, time, os

HERE=ROOT/'block_control'
STATE=HERE/'state'
ORACLE=HERE/'oracle'
PYTHON=str(ROOT/'.venv/bin/python')
SESSION='imatch_block_control'
MANUAL=STATE/'pause_requested'
def checkpoint(label):
    return STATE/(label+'.ok.json')

def alive_main():
    p=load(ROOT/'state/progress.json')
    try:
        cmd=(Path('/proc')/str(p['pid'])/'cmdline').read_bytes().split(b'\0')
        return b'run_pipeline.py' in cmd
    except FileNotFoundError:
        return False

def recover_main():
    if alive_main() or MANUAL.exists():
        return
    p=load(ROOT/'state/progress.json')
    stages=p['stages']
    if p['state']=='INTERRUPTED' or time.time()>p['started']+48*3600:
        return
    if p['state']=='PARTIAL_COMPLETION' and stages.get('full',{}).get('status')=='COMPLETED' and 'orchestrator' not in stages:
        return
    path=STATE/'main_recovery.json'
    prev=load(path) if path.exists() else {'attempts':0,'last':0}
    if prev['attempts']<3 and time.time()-prev['last']>60:
        rc=subprocess.run([str(ROOT/'resume_pipeline.sh')],cwd=ROOT).returncode
        save(path,dict(attempts=prev['attempts']+1,last=time.time(),returncode=rc))

def guard(gpu=False):
    p=load(ROOT/'state/progress.json')
    if MANUAL.exists():
        return 'INTERRUPTED'
    if time.time()>p['started']+CONFIG['max_hours']*3600-120:
        return 'SKIPPED_RESOURCE_LIMIT'
    r=resources()
    if r['bytes_used']>GIB*CONFIG['max_new_gib']-128*1024**2 or r['usable_free_bytes']<GIB*CONFIG['min_quota_free_gib']+128*1024**2:
        return 'SKIPPED_RESOURCE_LIMIT'
    if gpu:
        free=int(subprocess.check_output(['nvidia-smi','-i','0','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True).strip())
        if free<18000:
            return 'WAIT_GPU'
    return None

def status(stage,condition,**kw):
    save(STATE/'service.json',dict(pid=os.getpid(),stage=stage,status=condition,updated=clock_time(),**kw))

def stage(name,script,args=(),batch='all',gpu=False,force=False):
    if not force and checkpoint(name).exists():
        return True
    env={**os.environ,'IMATCH_EXPERIMENT':'block_control','BLOCK_CONTROL_BATCH':batch,
         'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','MKL_NUM_THREADS':'2','HF_HUB_OFFLINE':'1','CUDA_VISIBLE_DEVICES':'0'}
    for attempt in range(1,4):
        while (reason:=guard(gpu))=='WAIT_GPU':
            status(name,reason);recover_main();time.sleep(30)
        if reason:
            status(name,reason);return False
        status(name,'RUNNING',attempt=attempt)
        print(clock_time(),name,attempt,flush=True)
        with (HERE/'logs'/(name+'.log')).open('a') as log:
            proc=subprocess.Popen([PYTHON,'-u',str(script),*args],env=env,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                while proc.poll() is None:
                    recover_main()
                    if (reason:=guard()):
                        status(name,reason)
                        return False
                    try: proc.wait(timeout=10)
                    except subprocess.TimeoutExpired: pass
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try: proc.wait(10)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid,signal.SIGKILL);proc.wait()
            if proc.returncode==0:
                save(checkpoint(name),dict(stage=name,attempt=attempt,completed=clock_time()))
                return True
        print(name,'return code',proc.returncode,flush=True)
    save(STATE/(name+'.failed.json'),dict(updated=clock_time(),attempts=3))
    status(name,'FAILED');return False

def full_analysis():
    return stage('compare',HERE/'compare.py',force=True)

def main():
    # The intentional failure exercises automatic retry in the add-on only.
    stage('recovery_probe',HERE/'recovery_probe.py')
    if not stage('selection',HERE/'oracle.py',['prepare']):
        return
    for batch in ('smoke','all'):
        if not stage(batch+'_baseline',HERE/'oracle.py',['baseline'],batch,True):
            continue
        stage(batch+'_xai',ROOT/'scripts/attribution.py',['pilot'],batch,True)
        for size in ('2B','4B'):
            stage(batch+'_qwen'+size,ROOT/'scripts/vlm.py',['pilot','Qwen3-VL-'+size+'-Instruct'],batch,True)
        stage(batch+'_ablation',ROOT/'scripts/ablation.py',['full'],batch)
        full_analysis()
        if batch=='smoke':
            stage('verify_smoke',HERE/'validate_control.py')
    previous=None
    while True:
        recover_main()
        p=load(ROOT/'state/progress.json')
        files=list((ROOT/'results/ablation_full').glob('visloc_*.json'))
        # Refresh after new primary outputs and after primary 4B results are scored.
        stamp=max((f.stat().st_mtime for f in files),default=0)
        if previous!=stamp:
            full_analysis()
            previous=stamp
        if guard() or (not alive_main() and p['state'] in ['PARTIAL_COMPLETION','COMPLETED','INTERRUPTED']):
            break
        status('primary_results','WAITING')
        time.sleep(45)
    # Produce a final snapshot even when the original time/GPU budget expires.
    subprocess.run([PYTHON,str(HERE/'compare.py')],cwd=ROOT,check=True)
    status('report','COMPLETED' if checkpoint('all_ablation').exists() else 'PARTIAL_COMPLETION')

if __name__=='__main__':
    with (STATE/'service.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()
