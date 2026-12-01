"""Serialize remaining research GPU workers without changing running workers."""
import fcntl,os,sys,time
from common import PROJECT,EXPANDED,load
lease=None
def acquire():
    global lease
    state=PROJECT/'followup/state'
    if not state.is_dir():return
    if 'Qwen3-VL-8B-Instruct' in sys.argv and not EXPANDED:
        deadline=load(PROJECT/'state/progress.json')['started']+48*3600
        while not (state/'oracle_done.json').exists() and time.time()<deadline-7*3600:
            time.sleep(15)
    if not EXPANDED:
        # This worker was already running before the device lease was introduced.
        legacy=state/'stage_qwen2B100.json'
        while legacy.exists() and load(legacy).get('status')=='RUNNING' and load(legacy).get('attempt')==1 and not (state/'device0.lock').exists():
            time.sleep(10)
    if EXPANDED:
        while load(PROJECT/'state/progress.json')['stages'].get('Qwen3-VL-4B-Instruct',{}).get('status')=='RUNNING':
            time.sleep(10)
    lease=(state/'device0.lock').open('a+')
    fcntl.flock(lease,fcntl.LOCK_EX)
    lease.seek(0);lease.truncate();lease.write(str(os.getpid()));lease.flush()
