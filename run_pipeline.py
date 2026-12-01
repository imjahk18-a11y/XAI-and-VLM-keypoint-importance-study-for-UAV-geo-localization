#!/usr/bin/env python3
import fcntl
import signal
import subprocess
import sys
import traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'scripts'))
from common import *

GIB=1024**3
MODEL='Qwen3-VL-2B-Instruct'
STOP=False
def stop(sig,frame):
    global STOP
    STOP=True

def tree_bytes(root):
    # Atomic checkpoint renames may remove a directory entry during traversal.
    # Ignore that race only. Permission and storage errors still propagate.
    seen=set()
    total=0
    stack=[root]
    while stack:
        current=stack.pop()
        total+=os.lstat(current).st_size
        with os.scandir(current) as entries:
            for entry in entries:
                try:
                    stat=entry.stat(follow_symlinks=False)
                    if entry.is_dir(follow_symlinks=False):
                        stack.append(entry.path)
                        continue
                except FileNotFoundError:
                    continue
                if stat.st_nlink>1:
                    key=(stat.st_dev,stat.st_ino)
                    if key in seen:
                        continue
                    seen.add(key)
                total+=stat.st_size
    return total

def resources():
    used=tree_bytes(ROOT)
    quota=subprocess.check_output(['quota','-w'],text=True)
    mounts=[l.split() for l in quota.splitlines() if l.lstrip().startswith('/')]
    device=subprocess.check_output(['df','--output=source',str(ROOT)],text=True).splitlines()[-1].strip()
    row=next(r for r in mounts if r[0]==device)
    used_kib,soft,hard=map(int,(s.rstrip('*') for s in row[1:4]))
    quota_free=(min(n for n in [soft,hard] if n>0)-used_kib)*1024
    disk=os.statvfs(ROOT)
    free=min(quota_free,disk.f_bavail*disk.f_frsize)
    return dict(bytes_used=used,quota_free_bytes=quota_free,usable_free_bytes=free,measured=clock_time())

class Pipeline:
    def __init__(self):
        self.path=ROOT/'state/progress.json'
        self.state=load(self.path) if self.path.exists() else dict(started=time.time(),stages={})
        self.state.update(pid=os.getpid(),state='RUNNING',ready_to_disconnect=False,
                          navigation='UNSUPPORTED',navigation_reason='독립 출발점과 이동량 없음. 사용자 지시에 따라 보류')
        self.stages=self.state['stages']
        self.stages.pop('orchestrator',None)
        for stage in self.stages.values():
            if stage['status']=='RUNNING':
                stage.update(status='INTERRUPTED',reason='이전 프로세스 종료. 체크포인트에서 재개')
        self.limit=None
        self.last_check=0
        self.publish()

    def publish(self):
        self.state['updated']=clock_time()
        certificate=ROOT/'state/READY_TO_DISCONNECT.json'
        evidence=load(certificate) if certificate.is_file() else {}
        ready=bool(evidence.get('ready_to_disconnect') and evidence.get('pid')==os.getpid())
        self.state['ready_to_disconnect']=ready
        save(self.path,self.state)
        with writing(ROOT/'reports/STATUS.md') as f:
            label='READY_TO_DISCONNECT' if ready else 'NOT_READY_TO_DISCONNECT'
            f.write(f"# 실행 상태\n\n**[{label}]**\n\n{self.state['updated']} · {self.state['state']}\n\n")
            f.write('독립 출발점과 이동량이 없어 항법 재생 및 항법 상태 복원을 보류했다.\n\n')
            f.write('| 단계 | 상태 | 사유 |\n|---|---|---|\n')
            for k,v in self.stages.items():
                f.write(f"| {k} | {v['status']} | {v.get('reason','')} |\n")

    def mark(self,name,status,reason=''):
        self.stages[name]=dict(status=status,reason=reason,updated=clock_time())
        self.publish()
        print(clock_time(),name,status,reason,flush=True)

    def guard(self):
        if STOP:
            return 'INTERRUPTED','중단 요청'
        if time.time()-self.state['started']>CONFIG['max_hours']*3600:
            return 'SKIPPED_RESOURCE_LIMIT','48시간 제한'
        if time.monotonic()-self.last_check>=8:
            res=resources()
            self.state['resources']=res
            self.last_check=time.monotonic()
            self.publish()
            if res['bytes_used']>CONFIG['max_new_gib']*GIB-64*1024**2 or res['usable_free_bytes']<CONFIG['min_quota_free_gib']*GIB+64*1024**2:
                self.limit=('SKIPPED_RESOURCE_LIMIT','저장 공간 한도')
        return self.limit

    def stage(self,name,script,args=(),env=None,report=False):
        if self.stages.get(name,{}).get('status')=='COMPLETED' and not report:
            return True
        if not report and (why:=self.guard()):
            self.mark(name,*why)
            return False
        self.mark(name,'RUNNING')
        for attempt in range(1,CONFIG['retry_limit']+1):
            with (ROOT/f'logs/{name}.log').open('a') as log:
                print(clock_time(),'attempt',attempt,file=log,flush=True)
                p=subprocess.Popen([sys.executable,'-u',str(ROOT/'scripts'/script),*args],
                    cwd=ROOT,env={**os.environ,**(env or {})},stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                try:
                    while p.poll() is None:
                        why=None if report else self.guard()
                        if STOP or why:
                            why=why or ('INTERRUPTED','중단 요청')
                            self.mark(name,*why)
                            return False
                        time.sleep(1)
                finally:
                    if p.poll() is None:
                        os.killpg(p.pid,signal.SIGTERM)
                        try:
                            p.wait(10)
                        except subprocess.TimeoutExpired:
                            os.killpg(p.pid,signal.SIGKILL)
                            p.wait()
            if p.returncode==0:
                self.mark(name,'COMPLETED')
                return True
            print(clock_time(),name,'exit',p.returncode,'attempt',attempt,flush=True)
        self.mark(name,'FAILED',f'실행 오류. logs/{name}.log')
        return False

    def run(self):
        self.mark('navigation','UNSUPPORTED',self.state['navigation_reason'])
        self.mark('grad_cam','UNSUPPORTED','동결된 특징 추출기와 매칭 점수 사이에서 gradient가 끊김')
        if not self.stage('data','audit.py'):
            return
        self.stage('preflight','preflight.py')
        if self.stages['preflight']['status']=='COMPLETED' and self.stage('pilot_baseline','baseline.py',['pilot']):
            self.stage('pilot_xai','attribution.py',['pilot'])
            self.stage('pilot_vlm','vlm.py',['pilot',MODEL])
            self.stage('pilot_ablation','ablation.py',['pilot'])
            self.stage('pilot_fidelity','fidelity.py',['pilot'])
            self.stage('pilot_statistics','report.py',['pilot'])
            gate=self.stage('pilot_validation','validate.py',['pilot'])
            if gate and not STOP:
                self.mark('full','RUNNING','파일럿 통과. 구간별 체크포인트 사용')
                overlap={'RESEARCH_PILOT_OVERLAP':'1'}
                if self.stage('overlap_occlusion','overlap_occlusion.py'):
                    self.stage('overlap_full_ablation','ablation.py',['full'],overlap)
                    self.stage('overlap_full_fidelity','fidelity.py',['full'],overlap)
                # Process one segment at a time. Retain exact matched descriptors after all dense-score tests.
                for st in sorted({r['set'] for r in units('full')}):
                    env={'RESEARCH_SEGMENT':st}
                    if self.guard():
                        break
                    if not self.stage(st+'_baseline','baseline.py',['full'],env):
                        continue
                    self.stage(st+'_xai','attribution.py',['full'],env)
                    self.stage(st+'_vlm','vlm.py',['full',MODEL],env)
                    self.stage(st+'_ablation','ablation.py',['full'],env)
                    self.stage(st+'_fidelity','fidelity.py',['full'],env)
                    if all(self.stages[st+'_'+k]['status']=='COMPLETED' for k in ('xai','vlm','ablation','fidelity')):
                        self.stage(st+'_compact','compact.py',['full'],env)
                n_expected=len(units('full'))
                n_scored=len(list((ROOT/'results/ablation_full').glob('*.json')))
                n_fidelity=len(list((ROOT/'results/fidelity_full').glob('*.json')))
                complete=(n_expected==n_scored==n_fidelity)
                self.mark('full','COMPLETED' if complete else 'INTERRUPTED',
                          f'위치 제거 평가 {n_scored}/{n_expected}, 매칭 충실도 {n_fidelity}/{n_expected}')
                self.stage('full_statistics','report.py',['full'],report=True)
            else:
                self.mark('full','PENDING','파일럿 기술 검증 미통과')
        if self.stages.get('full',{}).get('status')!='COMPLETED' or STOP:
            return
        for size in ('4B','8B'):
            name='Qwen3-VL-'+size+'-Instruct'
            if why:=self.guard():
                self.mark(name,*why)
                continue
            meta=load(ROOT/'results'/('qwen'+size[:-1]+'_manifest.json'))
            model_bytes=sum(v['size'] for v in meta['siblings'] if v['rfilename'].endswith('.safetensors'))
            free=subprocess.check_output(['nvidia-smi','-i','0','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True)
            if float(free)*1024**2 < model_bytes+5*GIB:
                self.mark(name,'SKIPPED_RESOURCE_LIMIT','원본 가중치와 추론에 필요한 GPU 여유 메모리 부족')
                continue
            if size=='8B' and self.stages.get('Qwen3-VL-4B-Instruct',{}).get('status')!='COMPLETED':
                self.mark(name,'PENDING','4B 실행이 완료되지 않음')
                continue
            self.stage(name,'vlm.py',['full',name])
            limit=ROOT/'results'/name/'resource_limit.json'
            if size=='8B' and limit.exists():
                self.mark(name,'SKIPPED_RESOURCE_LIMIT','실측 파일럿 처리량 기준 48시간 한도 초과. 완료된 파일럿 결과 보존')
            # Include valid outputs even when a subsequent unit hit a resource limit.
            if any((ROOT/'results'/name).glob('visloc_*.json')) and not self.guard():
                self.stage(size+'_ablation','ablation.py',['full'])
                self.stage(size+'_fidelity','fidelity.py',['full'])
                self.stage(size+'_statistics','report.py',['full'],report=True)

def main():
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    with (ROOT/'state/pipeline.lock').open('a+') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print('이미 실행 중입니다.',flush=True)
            return 73
        runner=Pipeline()
        try:
            runner.run()
        except Exception:
            traceback.print_exc()
            runner.mark('orchestrator','FAILED','logs/master.log')
        finally:
            runner.state['state']='INTERRUPTED' if STOP else 'PARTIAL_COMPLETION'
            runner.publish()
            if not STOP:
                runner.stage('final_report','report.py',['final'],report=True)
            runner.publish()
    return 0

if __name__=='__main__':
    sys.exit(main())
