$progress=Join-Path $PSScriptRoot 'state/progress.json'
if (!(Test-Path $progress)) { 'No progress checkpoint yet'; return }
$s=Get-Content -Raw $progress | ConvertFrom-Json
$s | Format-List
$p=Get-Process -Id $s.pid -ErrorAction SilentlyContinue
if ($p -and $s.status -eq 'LOCAL_RESEARCH_RUNNING') {
    $proof=Join-Path $PSScriptRoot 'state/detach_proof.json'
    if ((Test-Path $proof) -and (Get-Content -Raw $proof | ConvertFrom-Json).verified) { '[SAFE_TO_CLOSE_VSCODE]' }
    $before=$p.TotalProcessorTime.TotalSeconds
    Start-Sleep -Milliseconds 500
    $p.Refresh()
    [pscustomobject]@{CPU_percent=[math]::Round(200*($p.TotalProcessorTime.TotalSeconds-$before)/[Environment]::ProcessorCount,1); RAM_MiB=[math]::Round($p.WorkingSet64/1MB,1)}; '[LOCAL_RESEARCH_RUNNING]'
}
$f=Join-Path $PSScriptRoot 'state/FINALIZATION_STATUS.json'
if (Test-Path $f) { Get-Content -Raw $f }
