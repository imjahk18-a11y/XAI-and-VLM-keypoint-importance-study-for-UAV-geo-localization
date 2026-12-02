"""All prediction functions consume only match geometry and archived scores."""
from time import perf_counter
import numpy as np
import cv2
from scipy.stats import kendalltau,rankdata
from data_adapter import load_json,projected,magsac,ROOT
from geometric_baselines import rank,spatial,coordinate_jac,logdet_order,delete_one,consistency
from weighted_dlt import WeightedDLT
from attribution_baselines import variants
from locig import attribute

METHODS=['Original','Uniform','Confidence','Robust','Geometry','Jacobian','Jacobian+Reliability','FD+Reliability','LocIG','LocIG+Reliability','LocIG+Boost','NoSpatial','NoRobust','Max-logDet']
FRACTIONS=(0,.05,.1,.2,.3,.5)

def measure(fn):
    t=perf_counter()
    return fn(),perf_counter()-t

def finite_difference(model,w):
    # Central differences of each observation weight about the uniform solution.
    total=(w@model.grams)[None,:]
    result=[]
    for delta in [-1.e-4,1.e-4]:
        _,v=np.linalg.eigh((total+delta*model.grams).reshape(-1,9,9))
        homogeneous=(v[:,:,0].reshape(-1,3,3)@model.center)@model.restore.T
        result.append(homogeneous[:,:2]/homogeneous[:,2:]/model.scale)
    return np.linalg.norm((result[1]-result[0])/2.e-4,axis=1)

def historic_scores(root,frame,c,idx):
    scores={}
    a=load_json(root/'results/ablation_full'/(frame+'.json'))
    if not np.array_equal(a['eligible'],idx):
        raise ValueError('archived candidate mismatch')
    scores.update({k:np.asarray(v,float) for k,v in a['values'].items() if len(v)==len(idx)})
    tag='selected' if root==ROOT else 'expanded'
    path=ROOT/'block_control/gradcam'/tag/(frame+'.npz')
    if path.exists():
        # Grad-CAM is optional. The audit independently records unreadable files.
        try:
            with np.load(path,allow_pickle=False) as z:
                if np.array_equal(c['id'],z['id']) and z['scores'].shape==c['id'].shape:
                    scores['grad_cam']=z['scores'][idx]
        except (EOFError,OSError,ValueError,KeyError):
            pass
    return scores

def get_attribution(model,references,steps):
    values=[];residuals=[]
    for ref in references:
        vectors,err=attribute(model,ref,steps)
        if not np.isfinite(vectors).all() or np.max(abs(err))>1e-4:
            raise ValueError('integration path failed component completeness')
        values.append(vectors);residuals.append(float(np.max(abs(err))))
    return np.mean(values,axis=0),max(residuals)

def predict(c,extras,pilot=False,steps=16):
    h=c['H']; base=projected(h)
    failed=base is None
    if failed:
        base=np.array([64.,64.])
    idx=np.flatnonzero(c['mask'])
    p,q=c['p'][idx],c['q'][idx]; n=len(idx)
    original=lambda:dict(pos=base.tolist(),failed=failed,fallback=True,seconds=0.)
    preds={m:original() for m in METHODS}
    preds['Original']['fallback']=False
    scores={}; removals=[]; tuning=[]; vectors=[]
    reason=None; times={}
    try:
        start=perf_counter()
        if failed or n<4:
            raise ValueError('original geometry unavailable')
        model=WeightedDLT(p,q)
        w=np.ones(n)
        uniform,j=model.solve(w,True)
        setup=perf_counter()-start
        conf=np.clip(c['confidence'][idx],0,1)
        cf,tc=measure(lambda:consistency(model,p,q))
        sp,ts=measure(lambda:spatial(p,q))
        cov=rank(sp)
        reliability=(.2+.8*cf)*(.5+.5*conf)*(.75+.25*cov)
        r=np.clip(reliability,.2,1)
        local=np.linalg.norm(j,axis=1)
        fd,tf=measure(lambda:finite_difference(model,w))
        cj,tj=measure(lambda:coordinate_jac(p,q))
        selection,tl=measure(lambda:logdet_order(model))
        loo,td=measure(lambda:delete_one(model)[0])
        refs=variants(p,conf)
        scores.update(Confidence=conf,Robust=cf,Geometry=r,Jacobian=local,FiniteDifference=fd,CoordinateJacobian=cj,Spatial=sp,**{'Max-logDet':selection,'ExactLOO':np.linalg.norm(loo-uniform,axis=1)})
        scoretime={'Geometry':tc+ts,'Jacobian':0,'FiniteDifference':tf,'CoordinateJacobian':tj,'Max-logDet':tl,'ExactLOO':td}
        scores.update(extras)
        def add(method,weights,cost):
            t=perf_counter()
            try:
                estimate=model.solve(weights)
                if not np.isfinite(estimate).all() or np.linalg.norm(estimate-base)>16:
                    raise ValueError('shift guard')
                preds[method]=dict(pos=estimate.tolist(),fallback=False,failed=False)
            except (ValueError,np.linalg.LinAlgError):
                pass
            preds[method]['seconds']=setup+cost+perf_counter()-t
        atten=lambda strength,rel:np.clip(rel*(1-(1-rel)*strength*.8),.2,1)
        add('Uniform',w,0)
        add('Confidence',.2+.8*conf,0)
        add('Robust',.2+.8*cf,tc)
        add('Geometry',r,tc+ts)
        add('Jacobian',.2+.8*rank(local),0)
        add('Jacobian+Reliability',atten(rank(local),r),tc+ts)
        add('FD+Reliability',atten(rank(fd),r),tc+ts+tf)
        k=max(4,int(np.ceil(.8*n)))
        add('Max-logDet',(selection>n-k).astype(float),tl)
        for name,reflist in refs.items():
            for s in ([8,16,32,64] if pilot else [steps]):
                if not pilot and name!='confidence':
                    continue
                t=perf_counter()
                try:
                    v,res=get_attribution(model,reflist,s)
                    elapsed=perf_counter()-t
                    score=np.linalg.norm(v,axis=1)
                    tuning.append(dict(reference=name,steps=s,seconds=elapsed,component_residual_m=res,ok=True,mean_norm_m=float(score.mean())))
                    if name=='confidence' and s==steps:
                        scores['LocIG']=score
                        vectors=v.tolist()
                        scoretime['LocIG']=elapsed
                        sensitive=rank(score)
                        add('LocIG',.2+.8*sensitive,elapsed)
                        add('LocIG+Reliability',atten(sensitive,r),elapsed+tc+ts)
                        add('LocIG+Boost',np.clip(r*(1+.8*r*sensitive),.2,1.8),elapsed+tc+ts)
                        add('NoSpatial',atten(sensitive,np.clip((.2+.8*cf)*(.5+.5*conf),.2,1)),elapsed+tc)
                        add('NoRobust',atten(sensitive,(.5+.5*conf)*(.75+.25*cov)),elapsed+ts)
                except (ValueError,np.linalg.LinAlgError) as exc:
                    tuning.append(dict(reference=name,steps=s,seconds=perf_counter()-t,ok=False,reason=str(exc)))
        for method in ['Confidence','Geometry','Jacobian','LocIG','Max-logDet','ExactLOO','integrated_gradients']:
            if method not in scores:
                continue
            order=np.argsort(-scores[method],kind='stable')
            for frac in FRACTIONS:
                weights=np.ones(n)
                weights[order[:int(np.ceil(frac*n))]]=0
                try:
                    out=model.solve(weights)
                    fallback=np.linalg.norm(out-base)>16
                except (ValueError,np.linalg.LinAlgError):
                    fallback=True
                removals.append(dict(method=method,fraction=frac,pos=(base if fallback else out).tolist(),fallback=bool(fallback)))
        times={k:float(v) for k,v in scoretime.items()}
    except (ValueError,np.linalg.LinAlgError,RuntimeError) as exc:
        reason=str(exc)
    return preds,scores,removals,tuning,vectors,times,reason

def targets(c,idx,gt):
    # Evaluation only. gt is measured in block-local metres.
    result={}
    for stage in ['fixed','magsac']:
        if stage=='fixed':
            try:
                model=WeightedDLT(c['p'][idx],c['q'][idx])
                base=model.solve(np.ones(len(idx))); positions=delete_one(model)[0]
            except (ValueError,np.linalg.LinAlgError):
                continue
        else:
            base=projected(magsac(c['p'],c['q'])[0])
            if base is None:
                base=np.full(2,64.)
            positions=[]
            for i in idx:
                keep=c['id']!=i
                pt=projected(magsac(c['p'][keep],c['q'][keep])[0])
                positions.append(np.full(2,64.) if pt is None else pt)
            positions=np.asarray(positions).reshape(-1,2)
        signed=np.linalg.norm(positions-gt,axis=1)-np.linalg.norm(base-gt)
        result[stage]={'displacement':np.linalg.norm(positions-base,axis=1),'signed':signed,'absolute':abs(signed)}
    return result

def evaluate_scores(scores,utility,seed):
    rows=[]
    for stage,targets_ in utility.items():
        for name,y in targets_.items():
            for method,x in scores.items():
                if method=='ExactLOO' and stage=='fixed' and name=='displacement':
                    continue
                ok=np.isfinite(x)&np.isfinite(y)
                xx,yy=x[ok],y[ok]
                if len(xx)<2 or not np.ptp(xx) or not np.ptp(yy):
                    continue
                rx,ry=rankdata(xx),rankdata(yy)
                k=int(np.ceil(.1*len(xx)))
                rng=np.random.default_rng(seed)
                a=np.lexsort((rng.permutation(len(xx)),-xx))[:k]
                b=np.lexsort((rng.permutation(len(xx)),-yy))[:k]
                rows.append([stage,name,method,float(np.corrcoef(rx,ry)[0,1]),float(kendalltau(xx,yy).statistic),len(set(a)&set(b))/k])
    return rows
