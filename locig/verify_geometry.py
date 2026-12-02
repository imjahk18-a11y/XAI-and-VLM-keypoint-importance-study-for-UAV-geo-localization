"""Validate feature-index round trips and solver conditioning on real caches."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
import numpy as np
import pandas as pd
from data_adapter import ROOT,ROOTS,HOME,read_frame,inputs,magsac
from analyze_results import table
from weighted_dlt import WeightedDLT
def main():
    rows=[]
    for cond,root in ROOTS.items():
        for frame in inputs(root):
            c=read_frame(root,frame)
            with np.load(root/'results/baseline'/(frame+'.npz'),allow_pickle=False) as z:
                residual=[]
                for k,idx,xy,s in [('k0','i','p',128.),('k1','j','q',256.)]:
                    if k in z:
                        delta=((z[k][z[idx]]+1)*s-.5)-c[xy]
                        residual.append(float(np.abs(delta).max(initial=0)))
                    else:
                        residual.append(np.nan)
            h,_=magsac(c['p'],c['q'])
            dh=np.nan if h is None else np.max(abs(h/np.linalg.norm(h)-c['H']/np.linalg.norm(c['H'])))
            idx=c['mask']; diff=np.nan; ratio=np.nan
            if idx.sum()>=4:
                model=WeightedDLT(c['p'][idx],c['q'][idx])
                d=model.design.reshape(-1,9)
                if len(d)==8:d=np.vstack([d,np.zeros(9)])
                _,s,v=np.linalg.svd(d,full_matrices=False)
                ratio=s[0]/max(s[-2],1e-15)
                pt=model.restore@v[-1].reshape(3,3)@model.center
                try:diff=np.linalg.norm(pt[:2]/pt[2]/4-model.solve(np.ones(idx.sum())))
                except ValueError:pass
            rows.append([cond,*residual,dh,diff,ratio])
    df=pd.DataFrame(rows,columns=['condition','query_roundtrip_px','map_roundtrip_px','homography_difference','svd_eigh_center_m','identifiable_subspace_condition'])
    result=df.groupby('condition').agg(['count','max','median'])
    result.columns=['_'.join(x) for x in result.columns]
    table('geometry_verification',result.reset_index())
    if df[['query_roundtrip_px','map_roundtrip_px']].max().max()>.1:
        raise ValueError('pixel to feature-index mismatch')
if __name__=='__main__':
    main()
