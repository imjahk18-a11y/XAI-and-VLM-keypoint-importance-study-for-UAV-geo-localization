"""Attribution from the original matched score to DeDoDe-G's last spatial convolution."""
import numpy as np
import torch
from torch.nn import functional as F
from pathlib import Path
import sys
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import PROJECT,CONFIG,writing,frame_id
from baseline import image,get_matcher
from imatch.geometry import turn
from imatch.blocks import crop_block

def gradcam(wrapper,c,images):
    lm=wrapper.m.matcher
    ids=c['id']
    if not len(ids):
        return np.empty(0),0.
    spatial=[]; captured=[]
    def record_spatial(module,inputs,out):
        spatial.append(out.detach())
    def record_args(module,inputs):
        captured.extend(t.detach() for t in inputs)
    conv=lm._descriptor.decoder.layers['1'].out_conv
    handles=[conv.register_forward_hook(record_spatial),lm.register_forward_pre_hook(record_args)]
    try:
        p,q,_,_=wrapper(*images)
    finally:
        for handle in handles:handle.remove()
    if not (np.array_equal(p,c['p']) and np.array_equal(q,c['q']) and len(spatial)==2 and len(captured)==4):
        raise ValueError('inference coordinate or layer mismatch')
    kps=[t.clone().contiguous() for t in captured[:2]]
    descs=[t.clone().contiguous().requires_grad_(True) for t in captured[2:]]
    it=iter(descs)
    hook=lm.input_proj.register_forward_pre_hook(lambda module,args:(next(it),))
    try:
        matrix=lm(*kps,*descs)['scores'][0]
        val=matrix[c['i'],c['j']].float()
        ref=torch.as_tensor(c['confidence'],device='cuda')
        if not torch.allclose(val,ref,atol=2e-5,rtol=1e-4):
            raise ValueError(f'Grad-CAM scalar forward mismatch: {(val-ref).abs().max().item()}')
        gd=torch.autograd.grad(val.mean(),descs)
    finally:
        hook.remove()
    # The final conv's first 256 channels are added directly to the upstream
    # descriptor grid. This branch has identity Jacobian before bilinear sampling.
    grads=[]
    for act,k,g in zip(spatial,kps,gd):
        leaf=act.clone().requires_grad_(True)
        sampled=F.grid_sample(leaf[:,:g.shape[-1]].float(),k[:,None],align_corners=False)[:,:,0].mT
        grads.append(torch.autograd.grad(sampled,leaf,grad_outputs=g)[0])
    endpoints=[]
    for side,(activation,grad,kp) in enumerate(zip(spatial,grads,kps)):
        weights=grad.float().mean(dim=(2,3))
        cam=torch.relu(torch.einsum('bc,bchw->bhw',weights,activation.detach().float()))
        cam=cam/cam.amax().clamp_min(1e-30)
        point=F.grid_sample(cam[:,None],kp[:,None],align_corners=False)[0,0,0]
        endpoints.append(point[c['i' if side==0 else 'j']])
    scores=torch.stack(endpoints).mean(0).detach().cpu().numpy()
    if not np.isfinite(scores).all():
        raise ValueError('nonfinite Grad-CAM')
    return scores,float((val-ref).abs().max().detach())

def generate(plans):
    pending=[(root,row,path) for root,row,path in plans if not path.exists() and
             (root/'results/baseline'/(frame_id(row)+'.npz')).exists()]
    if not pending:return
    wrapper=get_matcher('loma','cuda')
    wrapper.m.matcher.eval().requires_grad_(False)
    prev=None
    with ZipFile(CONFIG['archive']) as archive:
        for root,row,path in pending:
            if prev!=row['region']:
                city=image(archive,row['region']);prev=row['region']
            ident=frame_id(row)
            with np.load(root/'results/baseline'/(ident+'.npz')) as c:
                uav=turn(image(archive,row['uav']),int(c['angle']))
                scores,err=gradcam(wrapper,c,(uav,crop_block(city,*c['block'])))
                with writing(path,True) as file:
                    np.savez_compressed(file,id=c['id'],scores=scores,max_error=err)
            print('gradcam',root.name,ident,flush=True)
