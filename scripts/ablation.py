import argparse
import csv
import zlib
import cv2
import numpy as np
from common import *
from imatch.geometry import magsac, pose_from_homography

def geometry(c,active,mode):
    p,q=c['p'][active],c['q'][active]
    if len(p)<4:
        return None
    try:
        h=(cv2.findHomography(p,q,0)[0] if mode=='fixed' else magsac(p,q)[2])
        if h is None or not np.isfinite(h).all() or abs((h@[128.,128.,1.])[2])<1e-8:
            return None
        pose=pose_from_homography(h,1,int(c['angle']),(128.,128.))
        est=(np.array([pose['px'],pose['py']])*128+256+c['block']*256)
        return est if np.isfinite(est).all() else None
    except (cv2.error,ValueError,np.linalg.LinAlgError):
        return None

def controls(c,eligible):
    if not len(eligible):
        return {k:np.empty(0) for k in ['confidence','reprojection','leverage']}
    p,q=c['p'][eligible],c['q'][eligible]
    homog=np.c_[p,np.ones(len(p))]@c['H'].T
    error=np.linalg.norm(homog[:,:2]/homog[:,2:]-q,axis=1)
    # Linearized two-row homography design in centered, scaled coordinates.
    x,y=((p-128)/128).T
    u,v=((q-256)/256).T
    a=np.zeros((len(p),2,8))
    a[:,0,0:3]=np.c_[x,y,np.ones(len(p))]
    a[:,1,3:6]=a[:,0,0:3]
    a[:,0,6:]=np.c_[-u*x,-u*y]
    a[:,1,6:]=np.c_[-v*x,-v*y]
    a=a.reshape(-1,8)
    lev=np.einsum('ij,ji->i',a,np.linalg.pinv(a)).reshape(-1,2).sum(1)
    return dict(confidence=c['confidence'][eligible],reprojection=-error,leverage=lev)

def rankings(ident,c,scope='full'):
    eligible=np.flatnonzero(c['mask'])
    vals=controls(c,eligible)
    path=directory('xai')/(ident+'.npz')
    if path.exists():
        with np.load(path) as x:
            if not np.array_equal(c['id'],x['id']):
                raise ValueError('XAI ID mismatch')
            vals.update({k:x[k][eligible] for k in ('integrated_gradients','gradient_shap','occlusion') if k in x})
    extra=ROOT/'results/overlap_occlusion'/(ident+'.npz')
    if scope=='full' and extra.exists():
        with np.load(extra) as x:
            if not np.array_equal(c['id'],x['id']):
                raise ValueError('occlusion ID mismatch')
            vals['occlusion']=x['occlusion'][eligible]
    for model in ['Qwen3-VL-2B-Instruct','Qwen3-VL-4B-Instruct','Qwen3-VL-8B-Instruct']:
        path=ROOT/'results'/model/(ident+'.json')
        if path.exists():
            ratings=load(path)['ratings']
            if all(str(i) in ratings for i in eligible):
                vals[model]=np.array([ratings[str(i)]['importance'] for i in eligible])
    return eligible,vals

def fmt(x):
    return float(x) if np.isfinite(x) else None

def main(scope):
    cv2.setNumThreads(1)
    labels={(r['set'],int(r['k'])):np.array([float(r['map_x']),float(r['map_y'])])
            for r in csv.DictReader((ROOT/'results/evaluation/labels.csv').read_text().splitlines())}
    for row in units(scope):
        ident=frame_id(row)
        truth=labels[row['set'],row['k']]
        out=directory('ablation_'+scope)/(ident+'.json')
        with np.load(directory('baseline')/(ident+'.npz')) as f:
            c={k:f[k] for k in ['id','H','p','q','block','angle','confidence','mask']}
        ids,vals=rankings(ident,c,scope)
        if out.exists() and load(out)['methods']==list(vals):
            continue
        rng=np.random.default_rng(CONFIG['seed']+zlib.crc32(ident.encode()))
        tie=rng.permutation(len(ids))
        order={k:[ids[np.lexsort((tie,-v))]] for k,v in vals.items()}
        order['random']=[rng.permutation(ids) for _ in range(CONFIG['random_repeats'])]
        rows=[]; individual={}; base_rows={}
        for mode in ['fixed','ransac']:
            active=c['mask'].copy() if mode=='fixed' else np.ones(len(c['p']),bool)
            def result(removed):
                mask=active.copy()
                mask[removed]=False
                pred=geometry(c,mask,mode)
                estimate=c['block']*256+256 if pred is None else pred
                return dict(failed=pred is None,error_m=float(np.linalg.norm(estimate-truth)/4))
            base=result(np.empty(0,int))
            base_rows[mode]=base
            individual[mode]=[result([i]) for i in ids]
            for method,orders in order.items():
                for trial,rank in enumerate(orders):
                    for fraction in CONFIG[scope+'_fractions']:
                        n=min(len(ids),max(1,int(np.ceil(fraction*len(ids))))) if len(ids) else 0
                        r=result(rank[:n])
                        rows.append(dict(mode=mode,method=method,trial=trial,fraction=fraction,n=n,
                            delta_m=r['error_m']-base['error_m'],**r))
        save(out,dict(frame=ident,eligible=ids.tolist(),methods=list(vals),base=base_rows,
             values={k:[fmt(x) for x in v] for k,v in vals.items()},single=individual,rows=rows))
        pulse('ablation',ident)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('scope',choices=['pilot','full'])
    main(ap.parse_args().scope)
