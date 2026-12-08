param([string]$Out = "run.png", [double]$Wait = 4, [string]$AppArgs = "--second --quiet", [int]$X = 0, [int]$Y = 0, [int]$W = 0, [int]$H = 0, [switch]$Keep)
$exe = Join-Path $PSScriptRoot "../windows/bin/Release/net8.0-windows/SnowGlobe.exe"
$p = Start-Process -FilePath $exe -ArgumentList $AppArgs -PassThru
Start-Sleep -Seconds $Wait
& (Join-Path $PSScriptRoot "shot.ps1") -Out (Join-Path $PSScriptRoot $Out) -X $X -Y $Y -W $W -H $H
$p.Refresh()
"cpu_s=$([math]::Round($p.TotalProcessorTime.TotalSeconds,2)) mem_mb=$([math]::Round($p.WorkingSet64/1MB)) alive=$(-not $p.HasExited) pid=$($p.Id)"
if (-not $Keep) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
