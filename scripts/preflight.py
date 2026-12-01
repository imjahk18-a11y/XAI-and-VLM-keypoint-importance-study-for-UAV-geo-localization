import hashlib
import subprocess
import torch
from common import *
expected=load(REPO/'week2/E/configs/weights.expected.json')
weights=load(ROOT/'results/weights.json')
for item in weights['weights']:
    with open(item['path'],'rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=expected[item['filename']]['sha256']:
        raise ValueError(item['filename'])
if torch.cuda.device_count()!=1 or (torch.ones(2,device='cuda')*2).tolist()!=[2,2]:
    raise RuntimeError('CUDA preflight failed')
info={k:subprocess.check_output(cmd,text=True).strip() for k,cmd in {
    'gpu':['nvidia-smi','--query-gpu=name,driver_version,memory.total,memory.free','--format=csv,noheader'],
    'quota':['quota','-w'],'ram':['free','-b'],'repo':['git','-C',str(REPO),'rev-parse','HEAD']}.items()}
info.update(torch=torch.__version__,cuda=torch.version.cuda,python=sys.version,updated=clock_time())
save(ROOT/'results/preflight.json',info)
print(info)
