"""Dedicated, noninteractive Git transport. Never logs credential helper output."""
import json,os,subprocess,sys,urllib.request,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
REPO=ROOT/'publication'
SLUG='imjahk18-a11y/XAI-and-VLM-keypoint-importance-study-for-UAV-geo-localization'
URL='https://github.com/'+SLUG+'.git'
def git(*args,repo=REPO,strict=True,input=None):
    proc=subprocess.run(['git','-C',str(repo),'-c','credential.interactive=false','-c','core.hooksPath=/dev/null',*args],env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GIT_ASKPASS':'/bin/false','SSH_ASKPASS':'/bin/false'},input=input,text=True,capture_output=True,timeout=90)
    if strict and proc.returncode:raise RuntimeError(f'Git operation {args[0]} failed ({proc.returncode})')
    return proc
def identity():
    assert git('remote','get-url','--push','origin').stdout.strip()==URL
    assert git('remote','get-url','origin').stdout.strip()==URL
    assert git('branch','--show-current').stdout.strip()=='main'
def probe():
    identity()
    with urllib.request.urlopen('https://api.github.com/repos/'+SLUG,timeout=15) as f:m=json.load(f)
    assert m['full_name']==SLUG and m['default_branch']=='main'
    refs=git('ls-remote','origin','refs/heads/main').stdout.split()
    # A disposable commit supplies a source ref for a receive-pack dry run on an unborn main.
    with tempfile.TemporaryDirectory() as tmp:
        git('init','-q','-b','main',repo=tmp)
        git('-c','user.name=Transport check','-c','user.email=probe@localhost','commit','-q','--allow-empty','-m','Local transport check',repo=tmp)
        test=git('push','--dry-run',URL,'HEAD:refs/heads/main',strict=False,repo=tmp) if not refs else None
        if refs:
            git('fetch','--depth=1',URL,'refs/heads/main',repo=tmp)
            test=git('push','--dry-run',URL,'FETCH_HEAD:refs/heads/main',strict=False,repo=tmp)
    message=test.stderr.lower()
    failure=('no_noninteractive_credential' if any(k in message for k in ('could not read username','could not read password','terminal prompts disabled','unable to read askpass response')) else 'write_denied' if any(k in message for k in ('403','denied','authentication failed')) else 'dry_run_failed') if test.returncode else None
    return dict(write_failure=failure,repository=m['html_url'],visibility=m['visibility'],branch='main',remote_main=refs[0] if refs else None,write_dry_run=test.returncode==0,real_push=False)
