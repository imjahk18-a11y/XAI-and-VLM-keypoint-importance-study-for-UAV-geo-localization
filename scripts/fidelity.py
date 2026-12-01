import argparse
import zlib
import numpy as np
import torch
from zipfile import ZipFile
from scipy.stats import spearmanr
from common import *
from attribution import MatchTarget,get_matcher
from ablation import rankings
from baseline import image
from imatch.blocks import crop_block
from imatch.geometry import turn

def restore_dense(model, cache, archive, row, city):
    if 'd0' in cache:
        return cache
    matcher=model.m.matcher
    desc={}
    def collect(module,args,out):
        for name,t in zip(['k0','k1','d0','d1'],args):
            value=t[0].detach().float().cpu().numpy()
            if name in cache and not np.array_equal(cache[name],value):
                raise ValueError('restored keypoint mismatch')
            desc[name]=value
    hook=matcher.register_forward_hook(collect)
    try:
        p,q,_,_=model(turn(image(archive,row['uav']),int(cache['angle'])),crop_block(city,*cache['block']))
    finally:
        hook.remove()
    if not (np.array_equal(cache['p'],p) and np.array_equal(cache['q'],q)):
        raise ValueError('restored correspondence mismatch')
    return {**{k:cache[k] for k in ['i','j','confidence','k0_dtype','k1_dtype','d0_dtype','d1_dtype']},**desc}

def main(scope):
    wrapper=get_matcher('loma','cuda')
    model=wrapper.m.matcher.eval().requires_grad_(False)
    archive=ZipFile(CONFIG['archive'])
    last_region=None
    for row in units(scope):
        ident=frame_id(row)
        with np.load(directory('baseline')/(ident+'.npz')) as c:
            ids,vals=rankings(ident,c,scope)
            path=directory('fidelity_'+scope)/(ident+'.json')
            if path.exists() and set(load(path)['methods'])==set(vals):
                continue
            if 'd0' not in c and last_region!=row['region']:
                city=image(archive,row['region'])
                last_region=row['region']
            dense=restore_dense(wrapper,c,archive,row,city if 'd0' not in c else None)
            target=MatchTarget(model,dense)
            seed=CONFIG['seed']+zlib.crc32(ident.encode())
            rng=np.random.default_rng(seed)
            tie=rng.permutation(len(ids))
            grid=np.linspace(0,1,6)
            previous=load(path) if path.exists() else {}
            result=previous.get('curves',{})
            repeat=previous.get('repeated_seed_spearman',{})
            for method,value in vals.items():
                if len(ids)==0 or method in result:
                    continue
                order=ids[np.lexsort((tie,-value))]
                curves=[[],[]]
                for fraction in grid:
                    chosen=order[:int(np.ceil(len(ids)*fraction))]
                    # Alter only the eligible descriptor pairs, keeping other descriptors fixed.
                    curves[0].append(target.perturb(chosen))
                    curves[1].append(target.perturb(order[len(chosen):]))
                result[method]=dict(deletion=curves[0],insertion=curves[1],
                    deletion_auc=float(np.trapz(curves[0],grid)),insertion_auc=float(np.trapz(curves[1],grid)))
                if method=='gradient_shap' and len(ids)>=3:
                    rep=target.integrated(method,seed+1)[ids]
                    rho=float(spearmanr(value,rep).statistic)
                    repeat[method]=rho if np.isfinite(rho) else None
            save(path,dict(frame=ident,methods=list(vals),fractions=grid.tolist(),curves=result,
                           repeated_seed_spearman=repeat))
            pulse('fidelity',ident)
    archive.close()
if __name__=='__main__':
    from experiment_gpu import acquire
    acquire()
    ap=argparse.ArgumentParser()
    ap.add_argument('scope',choices=['pilot','full'])
    main(ap.parse_args().scope)
