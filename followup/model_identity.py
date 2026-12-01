from lib import *
import struct,json,math
from qwen_stream import REVISIONS
out=[]
for m in Q:
    if m==Q[0]:
        with (P/'weights'/m/'model.safetensors').open('rb') as f:
            n=struct.unpack('<Q',f.read(8))[0];header=json.loads(f.read(n))
        count=sum(math.prod(v['shape']) for k,v in header.items() if k!='__metadata__')
        rev='89644892e4d85e24eaac8bacfd4f463576704203'
        shards={v['path']:v['lfs']['oid'] for v in load(P/'results/qwen2_files.json') if v['path'].endswith('.safetensors')}
    else:
        v=load(P/('results/qwen'+m.split('-')[2][0]+'_manifest.json'));rev=v['sha'];count=v['safetensors']['total'];shards={z['rfilename']:z['lfs']['sha256'] for z in v['siblings'] if z['rfilename'].endswith('.safetensors')}
    out.append(dict(model='Qwen/'+m,revision=rev,stored_parameters=count,dtype='BF16',quantization='none',shard_sha256=json.dumps(shards),prompt='per_id_json_v2',decoding='greedy, max_new_tokens=31'))
table('tables/model_identity.csv',pd.DataFrame(out))
