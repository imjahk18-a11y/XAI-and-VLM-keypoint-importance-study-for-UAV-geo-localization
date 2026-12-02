$marker=Join-Path $PSScriptRoot 'state/stop.request'
if (Test-Path $marker) { Remove-Item -LiteralPath $marker }
& (Join-Path $PSScriptRoot 'run_autonomous.ps1')
