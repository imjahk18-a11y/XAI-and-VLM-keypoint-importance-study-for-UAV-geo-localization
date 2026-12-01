import sys,os,time,json,fcntl,subprocess,traceback,multiprocessing as mp
from pathlib import Path
M=Path(__file__).resolve().parent;P=M.parent
os.chdir(M)
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
os.environ['CUDA_VISIBLE_DEVICES']='';os.environ['MPLCONFIGDIR']=str(M/'state/matplotlib')
sys.path[:0]=[str(M/'scripts'),str(P/'scripts')]
from common import save,load,clock_time
from measure import work,allrows,E,CONTROL,frame_id
S=M/'state'
def main():
    lock=(S/'lock').open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return 73
    path=S/'progress.json';progress=load(path) if path.exists() else dict(started=time.time(),stages={})
    if progress.get('complete'):return 0
    progress['pid']=os.getpid()
    def status(name,state,**kw):
        progress.update(stage=name,updated=clock_time());progress['stages'][name]=dict(status=state,**kw);save(path,progress)
    def guard():
        if time.time()>progress['started']+12*3600-1200:raise TimeoutError('compute time budget')
        from runpy import run_path
        tree_bytes=run_path(str(P/'run_pipeline.py'))['tree_bytes']
        mb=tree_bytes(M)/1024**2
        device=subprocess.check_output(['df','--output=source',str(M)],text=True).splitlines()[-1].strip()
        lines=subprocess.check_output(['quota','-w'],text=True).splitlines()
        row=next(x.split() for x in lines if x.strip().startswith(device+' '))
        used,soft,hard=map(int,row[1:4])
        if mb>=4960 or (min(x for x in (soft,hard) if x)-used)*1024<5.2*1024**3:raise TimeoutError('disk budget')
    tasks=[(c,i,r) for c,root in [('A',P),('D',E)] for i,r in enumerate(allrows(root))]
    for stage,script in [('pilot',None),('validity','audit.py'),('frames',None),('statistics','aggregate.py'),('papers','papers.py'),('publication','publish.py')]:
        if progress['stages'].get(stage,{}).get('status')=='COMPLETED':continue
        for attempt in range(1,4):
            try:
                status(stage,'RUNNING',attempt=attempt)
                if script:
                    subprocess.run([sys.executable,str(M/'scripts'/script)],check=True,timeout=max(10,progress['started']+43200-time.time()))
                else:
                    selected=[t for t in tasks if stage!='pilot' or frame_id(t[2]) in CONTROL[:30]]
                    guard();start=time.time()
                    with mp.Pool(4) as pool:
                        for j,_ in enumerate(pool.imap_unordered(work,selected),1):
                            if j%20==0 or j==len(selected):
                                guard();status(stage,'RUNNING',completed=j,total=len(selected),attempt=attempt)
                    save(S/(stage+'_timing.json'),dict(seconds=time.time()-start,frames=len(selected)))
                status(stage,'COMPLETED',attempt=attempt);print(clock_time(),stage,'COMPLETED',flush=True);break
            except TimeoutError as exc:
                status(stage,'SKIPPED_RESOURCE_LIMIT',reason=str(exc));break
            except Exception:
                traceback.print_exc();status(stage,'FAILED',attempt=attempt)
                if attempt<3:time.sleep(8)
        if stage in ('pilot','validity') and progress['stages'][stage]['status']!='COMPLETED':return 1
        if stage in ('statistics','papers') and progress['stages'][stage]['status']!='COMPLETED':return 1
    progress['complete']=all(x['status']=='COMPLETED' for x in progress['stages'].values());save(path,progress)
if __name__=='__main__':sys.exit(main())
