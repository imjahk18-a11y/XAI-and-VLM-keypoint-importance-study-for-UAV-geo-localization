import os,sys,time,subprocess,signal,fcntl
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_pipeline import ROOT,resources,GIB
from common import load,save,clock_time
F=ROOT/'followup'
deadline=load(ROOT/'state/progress.json')['started']+48*3600
lane=sys.argv[1] if len(sys.argv)>1 else None
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2','CUDA_VISIBLE_DEVICES':'0','HF_HUB_OFFLINE':'1'}
def run(name,script,args=(),oracle=False,limit=200,refresh=False,gpu=False):
    path=F/'state'/('stage_'+name+'.json')
    if not refresh and path.exists() and load(path)['status']=='COMPLETED':return True
    def status(s,**extra):
        save(path,dict(stage=name,status=s,updated=clock_time(),**extra))
    stop=deadline-(3600 if gpu else 20)
    prev=load(path) if path.exists() else {}
    start=1 if refresh or prev.get('status')!='RUNNING' else int(prev.get('attempt',0))+1
    if not refresh and prev.get('status')=='FAILED':return False
    for attempt in range(start,4):
        while gpu and time.time()<stop:
            free=int(subprocess.check_output(['nvidia-smi','-i','0','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True))
            if free>18000:break
            time.sleep(20)
        r=resources()
        if time.time()>=stop or r['bytes_used']>15*GIB-128*1024**2 or r['usable_free_bytes']<5*GIB+128*1024**2:
            status('SKIPPED_RESOURCE_LIMIT');return False
        status('RUNNING',attempt=attempt)
        print(clock_time(),name,attempt,flush=True)
        with (F/'logs'/(name+'.log')).open('a') as log:
            p=subprocess.Popen([sys.executable,'-u',str(ROOT/script),*args],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
               env={**env,'IMATCH_EXPERIMENT':'expanded_oracle' if oracle else '', 'ORACLE_LIMIT':str(limit)},start_new_session=True)
            while p.poll() is None:
                try:p.wait(12)
                except subprocess.TimeoutExpired:
                    r=resources()
                    if time.time()>stop or r['bytes_used']>=15*GIB-64*1024**2 or r['usable_free_bytes']<5*GIB+64*1024**2:
                        os.killpg(p.pid,signal.SIGTERM);p.wait();status('SKIPPED_RESOURCE_LIMIT');return False
            if p.returncode==0:
                status('COMPLETED',attempt=attempt);return True
    status('FAILED',log=str(F/'logs'/(name+'.log')));return False
if __name__=='__main__':
 with (F/'state'/(lane+'.lock')).open('a+') as lock:
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:sys.exit(73)
    save(F/'state'/(lane+'_pid.json'),dict(pid=os.getpid(),started=clock_time()))
    if lane=='oracle':
        run('sample','followup/sample.py',oracle=True)
        for n in (100,200):
            if not run('baseline'+str(n),'block_control/oracle.py',['baseline'],True,n,gpu=True):break
            run('xai'+str(n),'scripts/attribution.py',['pilot'],True,n,gpu=True)
            for size in ('2B','4B'):
                run('qwen'+size+str(n),'scripts/vlm.py',['pilot','Qwen3-VL-'+size+'-Instruct'],True,n,gpu=True)
            run('ablation'+str(n),'scripts/ablation.py',['full'],True,n)
            run('cam'+str(n),'followup/expanded_cam.py',oracle=True,limit=n,gpu=True)
        save(F/'state/oracle_done.json',dict(updated=clock_time()))
    else:
        while time.time()<deadline-300:
            for name in ('quantitative','removal','cases','manuscript'):
                run(name,'followup/'+name+'.py',refresh=True)
            p=load(ROOT/'state/progress.json')
            if (F/'state/oracle_done.json').exists() and p['state']!='RUNNING':break
            time.sleep(min(600,max(1,deadline-time.time()-300)))
        for name in ('quantitative','removal','cases','manuscript'):run(name,'followup/'+name+'.py',refresh=True)
        save(F/'state/analysis_done.json',dict(updated=clock_time()))
