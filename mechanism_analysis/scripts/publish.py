from measure import M,P
from lib import doc,save,load,clock_time
from git_transport import REPO,URL,git,identity,probe
import json,shutil,subprocess,re
from pathlib import Path
def publish():
    base='b9499e7fe7365895799757428a3c86ca349ec19e';identity()
    result=dict(research='MECHANISM_ANALYSIS_COMPLETED',publication='PUSH_PENDING',baseline=base,branch='main',repository=URL,local_commit=None,remote_commit=None)
    def record():
        result['updated']=clock_time();save(M/'state/FINALIZATION_STATUS.json',result)
        doc(M/'reports/GIT_PUBLICATION_REPORT.md','# Git publication\n\n'+'\n\n'.join(f'{k} — {v}' for k,v in result.items()))
    def finish(reason):
        result['reason']=reason;record()
    if not load(P/'state/publication_rights.json')['approved']:result['publication']='PUBLICATION_REVIEW_REQUIRED';finish('Public scope has not been approved');return
    git('merge-base','--is-ancestor',base,'HEAD')
    # Reuse original publication worktree. No external files, raw checkpoints or image panels.
    new=['run_pipeline.py','run_autonomous.sh','resume_pipeline.sh','monitor_status.sh','finalize_research.sh','publish_to_git.sh','configs/analysis.yaml']
    new+=['scripts/'+n+'.py' for n in ['measure','audit','aggregate','sensitivity','papers','publish','git_transport','report_details']]
    new+=['tests/check_outputs.py']
    new += [str(x.relative_to(M)) for folder,exts in [('tables',{'.csv'}),('figures',{'.png','.pdf','.svg'}),('reports',{'.md'})] for x in sorted((M/folder).iterdir()) if x.suffix in exts and x.name not in ('GIT_PUBLICATION_REPORT.md',)]
    if not (M/'tables/hypothesis_evaluation.csv').exists() or not (P/'reports/PAPER_DRAFT_EN_V2.md').exists():raise RuntimeError('missing outputs')
    subprocess.run([str(P/'.venv/bin/python'),str(M/'tests/check_outputs.py')],check=True)
    try:
        check=probe();git('fetch','origin','main')
    except Exception:check={'write_dry_run':False}
    head=git('rev-parse','HEAD').stdout.strip()
    if git('status','--porcelain').stdout.strip():raise RuntimeError('publication worktree has independent changes')
    if check.get('remote_main') and check['remote_main']!=head:
        result['reason']='upstream diverged; preserving independent edits'
    names=['mechanism_analysis/'+n for n in new]+['reports/PAPER_DRAFT_KR_V2.md','reports/PAPER_DRAFT_EN_V2.md','README.md','references.bib','reports/FINAL_REPORT.md']
    for n in names:
        src=P/n;dst=REPO/n
        if src.is_symlink() or src.stat().st_size>=20*1024**2:raise ValueError(n)
        dst.parent.mkdir(exist_ok=True,parents=True)
        if n in ('README.md','reports/FINAL_REPORT.md','references.bib'):
            source=src.read_text()
            if n.endswith('.md'):text=dst.read_text().split('\n\n## Mechanism Analysis')[0]+'\n\n## Mechanism Analysis'+source.split('\n\n## Mechanism Analysis')[-1]
            else:text=dst.read_text().split('\n@misc{barath2020,')[0]+'\n@misc{barath2020,'+source.split('\n@misc{barath2020,')[-1]
            dst.write_text(text)
        else:shutil.copy2(src,dst)
        raw=dst.read_bytes()
        if re.search(rb'-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|hf_[A-Za-z0-9]{20,}',raw) or (b'/home/' + b'gpu_') in raw:raise ValueError('public scan '+n)
        if dst.suffix=='.csv' and set(dst.read_text().splitlines()[0].split(','))&{'lon','lat','map_x','map_y','frame','scene','descriptor'}:raise ValueError(n)
    git('add','--',*names);diff=git('diff','--cached','--stat').stdout
    (M/'state/staged_diff.txt').write_text(diff)
    if not set(git('diff','--cached','--name-only').stdout.splitlines())<=set(names):raise ValueError('unexpected staged paths')
    if diff:git('commit','-m','Analyze geometric and methodological causes of keypoint importance and localization utility discrepancy')
    result['local_commit']=git('rev-parse','HEAD').stdout.strip();record()
    if 'reason' in result or not check.get('write_dry_run'):finish(result.get('reason','noninteractive permission unavailable'));return
    for _ in range(3):
        if git('push','origin','main',strict=False).returncode==0:break
    out=git('ls-remote','origin','refs/heads/main',strict=False).stdout.split()
    result['remote_commit']=out[0] if out else None
    result['publication']='PUSHED' if result['local_commit']==result['remote_commit'] else 'PUSH_PENDING';record()
if __name__=='__main__':publish()
