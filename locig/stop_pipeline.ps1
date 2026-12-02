[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'state/stop.request'),'stop after current frame')
