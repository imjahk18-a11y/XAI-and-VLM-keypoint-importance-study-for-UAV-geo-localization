param([string]$Checkout=(Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'xai_vlm_publication'),[switch]$Push,[switch]$StageOnly)
$ErrorActionPreference='Stop'
$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='never'
$research=Split-Path $PSScriptRoot
$remote='https://github.com/imjahk18-a11y/XAI-and-VLM-keypoint-importance-study-for-UAV-geo-localization.git'
$utf8=New-Object System.Text.UTF8Encoding($false)
function GitRun { param([string[]]$GitArgs)
    $val=& git -C $Checkout @GitArgs
    if ($LASTEXITCODE) { throw "git command failed: $($GitArgs[0])" }
    return $val
}
if (!(Test-Path $Checkout)) { & git clone --single-branch --branch main $remote $Checkout; if ($LASTEXITCODE) { throw 'clone failed' } }
if ((GitRun @('remote','get-url','--push','origin')) -ne $remote -or (GitRun @('branch','--show-current')) -ne 'main') { throw 'Unexpected publication target' }
if ((Resolve-Path $Checkout).Path -eq (Resolve-Path $research).Path) { throw 'Separate checkout required' }
$files=Get-Content (Join-Path $PSScriptRoot 'configs/public_files.txt') -Encoding UTF8
$approvedPaths=@('README.md')+$files
if ((GitRun @('diff','--name-only')) -or (GitRun @('ls-files','--others','--exclude-standard'))) { throw 'Unreviewed worktree changes exist in publication checkout' }
foreach ($name in (GitRun @('diff','--cached','--name-only'))) {
    if ($name -notin $approvedPaths) { throw "Unrelated staged file: $name" }
}
GitRun @('fetch','origin','main')
GitRun @('merge','--ff-only','origin/main')
$files=Get-Content (Join-Path $PSScriptRoot 'configs/public_files.txt') -Encoding UTF8
foreach($f in $files) {
    if ($f -notmatch '^(locig/|reports/PAPER_DRAFT_(KR|EN)_V3\.md$)' -or $f -match '(\.\.|:|\\|^/|/(state|logs)/|\.(npz|npy|zip|pt|env|pem)$)') { throw "Unexpected allowlist entry $f" }
    $source=Get-Item -LiteralPath (Join-Path $research $f)
    if ($source.Length -gt 8MB) { throw "File exceeds 8 MiB: $f" }
    if ($source.Extension -eq '.csv') {
        $header=Get-Content -Encoding UTF8 -LiteralPath $source.FullName -TotalCount 1
        if ($header -match '(?i)(^|,)(frame|map_x|map_y|lat|lon|gps|descriptor|id|mask|uav|region)(,|$)') { throw "Private table schema: $f" }
    }
    if ($source.Extension -in @('.py','.ps1','.md','.csv','.yaml','.json','.tex','.txt','.svg')) {
        $body=[IO.File]::ReadAllText($source.FullName)
        if ($body -match ('gh'+'[pousr]_[A-Za-z0-9]{25,}|github_'+'pat_[A-Za-z0-9_]{30,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE '+'KEY-----|visloc_[0-9]{2}_s[0-9]{2}_k[0-9]{3}')) { throw "Sensitive value: $f" }
    }
    $dest=Join-Path $Checkout $f
    [IO.Directory]::CreateDirectory((Split-Path $dest)) | Out-Null
    [IO.File]::Copy($source.FullName,$dest,$true)
}
$readme=Join-Path $Checkout 'README.md'
$old=[IO.File]::ReadAllText($readme)
$section=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'reports/README_SECTION.md'))
$mark='## LocIG V3 '
$index=$old.IndexOf($mark)
if ($index -ge 0) { $old=$old.Substring(0,$index) }
[IO.File]::WriteAllText($readme,$old.TrimEnd()+[Environment]::NewLine+[Environment]::NewLine+$section,$utf8)
$stage=@('add','--','README.md')+$files
GitRun $stage
$allowed=@('README.md')+$files
$staged=GitRun @('diff','--cached','--name-only')
foreach($name in $staged) { if ($name -notin $allowed) { throw "Unexpected staged file: $name" } }
GitRun @('diff','--cached','--stat')
GitRun @('diff','--cached','--check')
if ($StageOnly) { return }
if ($staged) { GitRun @('commit','-m','Evaluate localization-aware keypoint attribution and geometry-guided localization improvement on a CPU-only pipeline') }
$local=GitRun @('rev-parse','HEAD')
if ($Push) {
    GitRun @('push','--dry-run','origin','main')
    GitRun @('push','origin','main')
    $published=((GitRun @('ls-remote','origin','refs/heads/main')) -split '\s+')[0]
    if ($published -ne $local) { throw 'Remote verification failed' }
    "[PUSHED] $local"
} else { "Local commit $local" }
