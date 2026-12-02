$ErrorActionPreference = 'Stop'
$python=Join-Path (Split-Path $PSScriptRoot) '.venv_locig/Scripts/python.exe'
if (Test-Path (Join-Path $PSScriptRoot 'state/stop.request')) { throw 'Use resume_pipeline.ps1 to resume a stopped run.' }
$p=Start-Process -FilePath $python -ArgumentList 'run_pipeline.py' -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'logs/stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'logs/stderr.log') -PassThru
$p.Id
