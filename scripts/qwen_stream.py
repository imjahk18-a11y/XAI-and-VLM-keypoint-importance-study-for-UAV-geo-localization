"""Load pinned official BF16 tensors directly into the inference process without a disk weight cache."""
import hashlib
import json
import math
import struct
import urllib.request
from urllib.parse import quote
from pathlib import Path
from common import ROOT, load, save

REVISIONS={'Qwen3-VL-4B-Instruct':'ebb281ec70b05090aa6165b016eac8ec08e71b17',
           'Qwen3-VL-8B-Instruct':'0c351dd01ed87e9c1b53cbc748cba10e6187ff3b'}

def url(name,path):
    return f'https://huggingface.co/Qwen/{name}/resolve/{REVISIONS[name]}/{quote(path)}?download=true'

def prepare(name,manifest):
    dest=ROOT/'weights'/name
    dest.mkdir(exist_ok=True)
    if manifest['sha']!=REVISIONS[name] or manifest['id']!='Qwen/'+name:
        raise ValueError('wrong upstream revision or repository')
    for item in manifest['siblings']:
        f=item['rfilename']
        if f.endswith('.safetensors') or f in ('.gitattributes','README.md'):
            continue
        if '/' in f or not f.endswith(('.json','.txt')):
            raise ValueError('unexpected metadata file')
        existing=ROOT/'weights/Qwen3-VL-2B-Instruct'/f
        if existing.exists() and existing.stat().st_size==item['size']:
            raw=existing.read_bytes()
        else:
            raw=b''
        def digest(buf):
            return hashlib.sha1(f'blob {len(buf)}\0'.encode()+buf).hexdigest()
        if digest(raw)!=item['blobId']:
            with urllib.request.urlopen(url(name,f),timeout=90) as response:
                raw=response.read(item['size']+1)
        if len(raw)!=item['size'] or digest(raw)!=item['blobId']:
            raise ValueError(f'model metadata hash differs: {f}')
        from common import writing
        with writing(dest/f,binary=True) as out:
            out.write(raw)
    return dest

def load_model(name,dest):
    import torch
    from accelerate import init_empty_weights
    from accelerate.utils import set_module_tensor_to_device
    from transformers import AutoConfig,GenerationConfig,Qwen3VLForConditionalGeneration
    from common import PROJECT
    manifest=load(PROJECT/'results'/('qwen'+name.split('-')[2][:-1]+'_manifest.json'))
    if manifest['sha']!=REVISIONS[name]:
        raise ValueError('revision mismatch')
    config=AutoConfig.from_pretrained(dest,local_files_only=True)
    with init_empty_weights(include_buffers=False):
        model=Qwen3VLForConditionalGeneration(config)
    names=dict(model.named_parameters())
    seen=set()
    index=load(dest/'model.safetensors.index.json')['weight_map']
    verified={}
    for item in manifest['siblings']:
        filename=item['rfilename']
        if not filename.endswith('.safetensors'):
            continue
        hasher=hashlib.sha256()
        with urllib.request.urlopen(url(name,filename),timeout=120) as stream:
            def read(n):
                data=bytearray(n)
                view=memoryview(data)
                pos=0
                while pos<n:
                    count=stream.readinto(view[pos:min(pos+4*1024**2,n)])
                    if not count:
                        raise EOFError(filename)
                    hasher.update(view[pos:pos+count])
                    pos+=count
                return data
            hsize=struct.unpack('<Q',read(8))[0]
            if hsize>32*1024**2:
                raise ValueError('invalid safetensors header')
            header=json.loads(read(hsize))
            header.pop('__metadata__',None)
            offset=0
            for key,spec in sorted(header.items(),key=lambda x:x[1]['data_offsets'][0]):
                start,end=spec['data_offsets']
                if start!=offset or key not in names or key in seen or index.get(key)!=filename:
                    raise ValueError('unexpected key or offset '+key)
                dtype={'BF16':torch.bfloat16,'F32':torch.float32}[spec['dtype']]
                shape=spec['shape']
                if tuple(shape)!=tuple(names[key].shape) or end-start!=math.prod(shape)*dtype.itemsize:
                    raise ValueError('weight shape mismatch '+key)
                value=torch.frombuffer(read(end-start),dtype=dtype).reshape(shape)
                set_module_tensor_to_device(model,key,'cuda:0',value=value,dtype=torch.bfloat16)
                del value
                offset=end
                seen.add(key)
            if 8+hsize+offset!=item['size'] or stream.read(1):
                raise ValueError('shard size mismatch')
        if hasher.hexdigest()!=item['lfs']['sha256']:
            raise ValueError('shard digest mismatch')
        verified[filename]=hasher.hexdigest()
        print('verified',name,filename,flush=True)
    if seen!=set(index):
        raise ValueError('index coverage incomplete')
    model.tie_weights()
    if any(p.is_meta for p in model.parameters()):
        raise ValueError('uninitialized weights')
    model=model.to('cuda:0').eval()
    model.generation_config=GenerationConfig.from_pretrained(dest,local_files_only=True)
    save(ROOT/'results'/(name+'_loaded.json'),dict(revision=REVISIONS[name],shards=verified,device='cuda:0',dtype='bfloat16'))
    return model
