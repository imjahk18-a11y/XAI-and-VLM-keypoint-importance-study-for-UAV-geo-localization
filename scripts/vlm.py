import argparse
import io
import math
import random
import re
import zlib
from zipfile import ZipFile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import torch
from transformers import AutoProcessor, Qwen3VLForConditionalGeneration
from common import *
from baseline import image
from imatch.blocks import crop_block
from imatch.geometry import turn

def panel(rgb,points,ids):
    im=Image.fromarray(rgb).convert('RGB').resize((560,560))
    pen=ImageDraw.Draw(im)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14)
    for local,idx in enumerate(ids,1):
        x,y=np.rint(points[idx]*[560/rgb.shape[1],560/rgb.shape[0]]).astype(int)
        pen.ellipse((x-4,y-4,x+4,y+4),outline='yellow',width=2)
        tx=int(np.clip(x+5,0,532)); ty=int(np.clip(y-13,0,538))
        pen.text((tx,ty),str(local),font=font,fill='white',stroke_width=2,stroke_fill='black')
    return im

PROMPT="""Compare the same numbered locations in image A (rotated aerial view) and B (reference map block).
For each number give [number, semantic agreement 0-4, structural distinctiveness 0-4, spatial usefulness 0-4, importance 0-4, short visible reason in English].
0 means very low, 4 very high. A repeated texture or a conflicting structure may deserve low importance.
Judge spatial usefulness for aligning these two images considering point spread.
Only report what can be seen. Return one JSON array of rows in order. Numbers to grade: """

def parse(raw,count):
    cleaned=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$', '', raw.strip())
    data=json.loads(cleaned)
    if not isinstance(data,list) or len(data)!=count:
        raise ValueError('wrong number of rows')
    out={}
    for row in data:
        if not isinstance(row,list) or len(row)!=6:
            raise ValueError('invalid row')
        idx,*values,reason=row
        if type(idx) is not int or not 1<=idx<=count or idx in out:
            raise ValueError('unexpected or repeated ID')
        if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=4 for x in values):
            raise ValueError('invalid rating')
        if not isinstance(reason,str) or not reason.strip():
            raise ValueError('missing rationale')
        out[idx]=dict(zip(['semantic_agreement','distinctiveness','spatial_usefulness','importance','reason'],[*values,reason]))
    return out

class RowGrammar:
    """Constrain JSON syntax. The model chooses the ID, four ratings and the words."""
    def __init__(self,tokenizer,start):
        self.start=start
        def single(s):
            tok=tokenizer.encode(s,add_special_tokens=False)
            if len(tok)!=1:
                raise ValueError(f'expected one token for {s}')
            return tok[0]
        self.digits=[single(str(i)) for i in range(5)]
        self.ids=[single(str(i)) for i in range(1,9)]
        self.comma=single(',')
        self.quote=single(',"')
        self.close=single('"]')
        self.eos=tokenizer.eos_token_id
        self.forbidden=[v for k,v in tokenizer.get_vocab().items()
                        if any(c in k for c in ['"','[',']','\\','Ċ','č']) or k.startswith('<|')]
        self.forbidden=list(set(self.forbidden)-{self.close})

    def __call__(self,tokens,scores):
        step=tokens.shape[1]-self.start
        allowed=None
        if step==0:
            allowed=self.ids
        elif step in (2,4,6,8):
            allowed=self.digits
        elif step in (1,3,5,7):
            allowed=[self.comma]
        elif step==9:
            allowed=[self.quote]
        elif step>=29:
            allowed=[self.close]
        if allowed is not None:
            limited=torch.full_like(scores,float('-inf'))
            limited[:,allowed]=scores[:,allowed]
        else:
            limited=scores.clone()
            limited[:,self.forbidden]=float('-inf')
            if step<12:
                limited[:,self.close]=float('-inf')
        if step>=12:
            done=tokens[:,-1]==self.close
            limited.masked_fill_(done[:,None],float('-inf'))
            limited[:,self.eos]=torch.where(done,0.,limited[:,self.eos])
        return limited

def main(scope,model_name):
    from transformers import LogitsProcessorList
    weights=PROJECT/'weights'/model_name
    proc=AutoProcessor.from_pretrained(weights,local_files_only=True)
    proc.tokenizer.padding_side='left'
    if (weights/'model.safetensors').is_file():
        model=Qwen3VLForConditionalGeneration.from_pretrained(weights,local_files_only=True,dtype=torch.bfloat16,
                                                              device_map={'':'cuda:0'}).eval()
    else:
        from qwen_stream import load_model
        model=load_model(model_name,weights)
    out=directory(model_name)
    with ZipFile(CONFIG['archive']) as archive:
        last=None
        rows=units(scope)
        if scope=='full' and model_name!='Qwen3-VL-2B-Instruct':
            pilot=units('pilot')
            pilot_ids={frame_id(r) for r in pilot}
            rows=pilot+[r for r in rows if frame_id(r) not in pilot_ids]
        eight_ids=None
        for row_idx,row in enumerate(rows):
            ident=frame_id(row)
            if scope=='full' and model_name!='Qwen3-VL-2B-Instruct' and row_idx==len(units('pilot')):
                pilot_results=[load(out/(frame_id(r)+'.json')) for r in units('pilot')]
                if any(r['missing_ids'] for r in pilot_results):
                    raise ValueError('larger-model pilot failed ID validation')
                if model_name=='Qwen3-VL-8B-Instruct':
                    seconds=sum(r['seconds'] for r in pilot_results)
                    rated=sum(len(r['ratings']) for r in pilot_results)
                    pending=[r for r in rows[row_idx:] if not (out/(frame_id(r)+'.json')).exists()]
                    total=0
                    for r in pending:
                        with np.load(directory('baseline')/(frame_id(r)+'.npz')) as baseline:
                            total+=len(baseline['id'])
                    remaining=load(ROOT/'state/progress.json')['started']+CONFIG['max_hours']*3600-time.time()
                    projected=seconds*total/max(rated,1)*1.15
                    # Reserve time for the mandatory follow-up analyses. If the full
                    # run will not fit, preserve the pilot and draw a fixed shared subset.
                    if (out/'resource_limit.json').exists() and 'additional_ids' in load(out/'resource_limit.json'):
                        eight_ids=set(load(out/'resource_limit.json')['additional_ids'])
                    elif projected+6*3600>remaining:
                        shuffled=list(rows[row_idx:])
                        random.Random(20261130).shuffle(shuffled)
                        target_count=len(pilot_results)
                        for budget_n in (200,100):
                            sample=shuffled[:budget_n-len(pilot_results)]
                            need=0
                            for chosen in sample:
                                if not (out/(frame_id(chosen)+'.json')).exists():
                                    with np.load(directory('baseline')/(frame_id(chosen)+'.npz')) as baseline:
                                        need+=len(baseline['id'])
                            if 1.15*seconds*need/max(rated,1)+6*3600<=remaining:
                                target_count=budget_n
                                break
                        selected=shuffled[:target_count-len(pilot_results)]
                        eight_ids={frame_id(r) for r in selected}
                        save(out/'resource_limit.json',dict(projected_seconds=projected,remaining_seconds=remaining,
                             target_frames=target_count,seed=20261130,additional_ids=sorted(eight_ids),
                             reason='원래 48시간 한도와 필수 후속 분석 예약'))
            if eight_ids is not None and ident not in eight_ids:
                continue
            path=out/(ident+'.json')
            if path.exists() and load(path).get('condition')=='per_id_json_v2':
                continue
            with np.load(directory('baseline')/(ident+'.npz')) as c:
                if row['region']!=last:
                    city=image(archive,row['region'])
                    last=row['region']
                a=turn(image(archive,row['uav']),int(c['angle']))
                b=crop_block(city,*c['block'])
                pts,mp=c['p'],c['q']
            ids=list(range(len(pts)))
            random.Random(CONFIG['seed']+zlib.crc32(ident.encode())).shuffle(ids)
            checkpoint=ROOT/'state/checkpoints/per_id_json_v2'/model_name/(ident+'.json')
            record=load(checkpoint) if checkpoint.exists() else dict(condition='per_id_json_v2',model=model_name,
                frame=ident,ratings={},errors=[],seconds=0.,gpu_peak_bytes=0,reason_length_capped=0)
            def score(tasks,depth=0):
                start=time.monotonic()
                torch.cuda.reset_peak_memory_stats()
                pictures=[];prompts=[]
                for page,local in tasks:
                    ims=[panel(a,pts,page),panel(b,mp,page)]
                    pictures.extend(ims)
                    content=[{'type':'image','image':im} for im in ims]
                    question=(f'Rate ONLY point number {local} in the aerial and map images. Use a single JSON row '
                               '[point number, semantic agreement, structural distinctiveness, spatial usefulness, importance, '
                               '"brief visible evidence"]. Each rating is 0 (very low) to 4 (very high). '
                               'Compare the marked areas. Give one concrete visual phrase of at most eight words.')
                    content.append({'type':'text','text':question})
                    prompts.append(proc.apply_chat_template([dict(role='user',content=content)],tokenize=False,
                                                            add_generation_prompt=True)+'[')
                feed=proc(text=prompts,images=pictures,padding=True,return_tensors='pt').to('cuda')
                grammar=RowGrammar(proc.tokenizer,feed.input_ids.shape[1])
                failed=[]
                try:
                    with torch.inference_mode():
                        seq=model.generate(**feed,max_new_tokens=31,do_sample=False,
                                           logits_processor=LogitsProcessorList([grammar]))
                    texts=proc.batch_decode(seq[:,feed.input_ids.shape[1]:],skip_special_tokens=True)
                    for (page,local),reply in zip(tasks,texts):
                        raw='['+reply
                        try:
                            r=json.loads(raw)
                            if not isinstance(r,list) or len(r)!=6 or r[0]!=local:
                                raise ValueError('returned ID or row shape mismatch')
                            parsed=parse(json.dumps([[1,*r[1:]]]),1)[1]
                            record['ratings'][str(page[local-1])]=parsed
                        except ValueError as exc:
                            record['errors'].append(dict(id=page[local-1],error=str(exc),raw=raw,depth=depth))
                            failed.append((page,local))
                    record['reason_length_capped']+=sum(
                        (int((x==grammar.close).nonzero()[0])==29) for x in seq[:,feed.input_ids.shape[1]:] if (x==grammar.close).any())
                except torch.OutOfMemoryError as exc:
                    record['errors'].append(dict(error=str(exc),batch=len(tasks),depth=depth))
                    failed=tasks
                finally:
                    del feed
                    record['seconds']+=time.monotonic()-start
                    record['gpu_peak_bytes']=max(record['gpu_peak_bytes'],torch.cuda.max_memory_allocated())
                    save(checkpoint,record)
                if failed and depth<2:
                    torch.cuda.empty_cache()
                    step=max(1,len(failed)//2)
                    for k in range(0,len(failed),step):
                        score([([page[local-1]],1) for page,local in failed[k:k+step]],depth+1)
            tasks=[]
            for start in range(0,len(ids),8):
                page=ids[start:start+8]
                tasks.extend((page,i) for i,idx in enumerate(page,1) if str(idx) not in record['ratings'])
            for start in range(0,len(tasks),16):
                score(tasks[start:start+16])
            record['missing_ids']=[i for i in ids if str(i) not in record['ratings']]
            save(path,record)
            pulse('vlm',ident)
if __name__=='__main__':
    from experiment_gpu import acquire
    acquire()
    ap=argparse.ArgumentParser()
    ap.add_argument('scope',choices=['pilot','full'])
    ap.add_argument('model',default='Qwen3-VL-2B-Instruct',nargs='?')
    args=ap.parse_args()
    main(args.scope,args.model)
