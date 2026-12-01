import numpy as np
from common import *
scope=sys.argv[1]
checks={'same_ids':True,'gradient_finite':True,'nonzero_gradient_observed':False,'vlm_ids_complete':True,
        'baseline_repeat':True,'ablation':True,'fidelity':True,'schema_isolated':True}
failed_frames=[]
errors=0
for row in units(scope):
    ident=frame_id(row)
    checks['schema_isolated'] &= set(row)=={'set','k','uav','region'}
    with np.load(directory('baseline')/(ident+'.npz')) as b, np.load(directory('xai')/(ident+'.npz')) as x:
        checks['same_ids'] &= bool(np.array_equal(b['id'],x['id']))
        checks['baseline_repeat'] &= bool(b['reference_checked'])
        for method in ['integrated_gradients','gradient_shap']:
            checks['gradient_finite'] &= bool(np.isfinite(x[method]).all())
        checks['nonzero_gradient_observed'] |= bool(np.any(x['gradient_shap']) and np.any(x['integrated_gradients']))
        v=load(directory('Qwen3-VL-2B-Instruct')/(ident+'.json'))
        if set(map(int,v['ratings']))!=set(b['id'].tolist()):
            checks['vlm_ids_complete']=False
            failed_frames.append(ident)
        errors+=len(v['errors'])
        a=load(directory('ablation_'+scope)/(ident+'.json'))
        checks['ablation'] &= set(a['single'])=={'fixed','ransac'} and len(a['single']['fixed'])==int(b['mask'].sum())
        checks['fidelity'] &= (directory('fidelity_'+scope)/(ident+'.json')).exists()
passed=all(checks.values())
save(ROOT/'results'/f'{scope}_validation.json',dict(passed=passed,checks=checks,invalid_frames=failed_frames,
     invalid_generation_attempts=errors,navigation='UNSUPPORTED'))
if not passed:
    raise SystemExit('기술 검증 미통과 '+str(checks))
