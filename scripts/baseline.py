import argparse
import time
from zipfile import ZipFile
import cv2
import numpy as np
import torch
from common import *
from imatch.blocks import crop_block
from imatch.matchers import get_matcher
from imatch.pipeline import localize
from imatch.geometry import turn

def image(archive, name):
    raw = np.frombuffer(archive.read(name), np.uint8)
    return cv2.cvtColor(cv2.imdecode(raw, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)

class RegionIndex:
    """Generate candidate blocks from pixels of the supplied regional map."""
    def __init__(self, city):
        self.city = city
        self.sift = cv2.SIFT_create(1800)
        points, descriptors = [], []
        for y in range(0, city.shape[0], 512):
            for x in range(0, city.shape[1], 512):
                tile = cv2.cvtColor(city[y:y+512,x:x+512],cv2.COLOR_RGB2GRAY)
                k, d = self.sift.detectAndCompute(tile,None)
                if d is not None:
                    descriptors.append(d)
                    points.extend((p.pt[0]+x,p.pt[1]+y) for p in k)
        self.xy=np.array(points)
        self.flann=cv2.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=48))
        if descriptors:
            self.flann.add([np.concatenate(descriptors)])
            self.flann.train()

    def candidates(self, uav):
        h,w=self.city.shape[:2]
        votes=np.zeros((h//256-1,w//256-1))
        _,d=self.sift.detectAndCompute(cv2.cvtColor(uav,cv2.COLOR_RGB2GRAY),None)
        if d is not None and len(self.xy)>=2:
            for first,second in self.flann.knnMatch(d,k=2):
                x,y=self.xy[first.trainIdx]
                bx,by=np.clip(np.rint((np.array([x,y])-256)/256).astype(int),0,[votes.shape[1]-1,votes.shape[0]-1])
                votes[by,bx]+=max(0.,1-first.distance/max(second.distance,1e-8))**3
        ids=np.argsort(-votes.ravel(),kind='stable')[:3]
        return [(int(i%votes.shape[1]),int(i//votes.shape[1])) for i in ids]

def measure(matcher, uav, region, repeat):
    angles=[0,90,180,270]
    chosen=None
    tests=[]
    for bx,by in region.candidates(uav):
        block=crop_block(region.city,bx,by)
        recs,best=localize(matcher,uav,block,(0,0,0),angles=angles,stop_inl=15)
        tests.append(dict(block=[bx,by],inliers=[r['n_inl'] for r in recs]))
        selected=best or max(recs,key=lambda r:r['n_inl'])
        if chosen is None or selected['n_inl']>chosen[0]['n_inl']:
            chosen=(selected,bx,by,block)
        if selected['n_inl']>=15:
            break
    reference,bx,by,block=chosen
    angle=reference['angle']
    lm=matcher.m.matcher
    cache={}
    def capture(module,args,out):
        k0,k1,d0,d1=args
        # PyTorch bfloat16 arrays are losslessly stored in a float32 container.
        for name,t in zip(['k0','k1','d0','d1'],args):
            cache[name+'_dtype']=np.array(str(t.dtype).split('.')[-1])
            cache[name]=t[0].detach().float().cpu().numpy()
        scores=out['scores'][0]
        val,j=scores.max(1)
        ii=torch.arange(len(j),device=j.device)
        valid=(ii==scores.argmax(0)[j]) & (val>lm.cfg.filter_threshold)
        cache['i']=ii[valid].cpu().numpy()
        cache['j']=j[valid].cpu().numpy()
        cache['confidence']=val[valid].float().cpu().numpy()
    hook=lm.register_forward_hook(capture)
    try:
        p,q,H,mask=matcher(turn(uav,angle),block)
    finally:
        hook.remove()
    # Apply the wrapper's pixel bounds to the corresponding dense score indices.
    # Compute coordinates through precisely the wrapper's resize and rescale convention.
    fn=lm.forward.__globals__['to_pixel_coords']
    for key,idx,im in [('k0','i',uav),('k1','j',block)]:
        t=torch.from_numpy(im.copy()).permute(2,0,1).float()/255.
        inp,shape=matcher.m.preprocess(t)
        dims=inp.shape[-2:]
        pts=fn(torch.from_numpy(cache[key][cache[idx]]),*dims)
        # Reproduce arithmetic in the keypoint type (float32 in LoMa).
        xy=np.asarray(matcher.m.rescale_coords(pts,*shape,*dims))-0.5
        cache['xy'+idx]=xy
    a,b=cache.pop('xyi'),cache.pop('xyj')
    keep=((a>=0)&(a<[uav.shape[1],uav.shape[0]])&(b>=0)&(b<[block.shape[1],block.shape[0]])).all(1)
    for key in ('i','j','confidence'):
        cache[key]=cache[key][keep]
    if not (np.allclose(a[keep],p,atol=.1) and np.allclose(b[keep],q,atol=.1)):
        raise ValueError('feature ID to pixel mismatch')
    if H is None:
        H=np.full((3,3),np.nan)
    if repeat and reference['n_inl']!=int(mask.sum()):
        raise ValueError('repeat inlier count differs')
    if repeat and 'px' in reference:
        center=H@np.array([128.,128.,1.])
        actual=(center[:2]/center[2]-256)/128
        if not np.allclose(actual,[reference['px'],reference['py']],atol=1e-3):
            raise ValueError('repeat selected pose differs')
    cache.update(p=p,q=q,H=H,mask=mask,block=np.array([bx,by]),angle=np.array(angle),
                 id=np.arange(len(p)),trials=np.array(json.dumps(tests)),reference_checked=np.array(repeat))
    return cache

def main(scope):
    torch.set_num_threads(2)
    cv2.setNumThreads(2)
    torch.manual_seed(CONFIG['seed'])
    matcher=get_matcher('loma','cuda')
    matcher.m.matcher.eval()
    previous=None
    out=directory('baseline')
    with ZipFile(CONFIG['archive']) as archive:
        for row in units(scope):
            ident=frame_id(row)
            path=out/(ident+'.npz')
            if path.exists():
                continue
            if previous!=row['region']:
                cv2.setRNGSeed(CONFIG['seed'])
                region=RegionIndex(image(archive,row['region']))
                previous=row['region']
            t=time.monotonic()
            torch.cuda.reset_peak_memory_stats()
            result=measure(matcher,image(archive,row['uav']),region,scope=='pilot')
            result['seconds']=time.monotonic()-t
            result['gpu_peak_bytes']=torch.cuda.max_memory_allocated()
            with writing(path,binary=True) as f:
                np.savez_compressed(f,**result)
            pulse('baseline',ident)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('scope',choices=['pilot','full'])
    main(ap.parse_args().scope)
