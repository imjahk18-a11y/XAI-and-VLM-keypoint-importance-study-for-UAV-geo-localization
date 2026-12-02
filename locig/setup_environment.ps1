$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$env:CUDA_VISIBLE_DEVICES = ''
$python = Join-Path $root '.venv_locig/Scripts/python.exe'
if (!(Test-Path $python)) { py -3.10 -m venv (Join-Path $root '.venv_locig'); if ($LASTEXITCODE) { exit $LASTEXITCODE } }
& $python -m pip install --no-cache-dir -r (Join-Path $PSScriptRoot 'requirements_cpu.txt')
exit $LASTEXITCODE
