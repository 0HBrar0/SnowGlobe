param([double]$Secs = 8, [string]$AppArgs = "--second --quiet --stats")
# Runs the app, prints per-thread CPU over $Secs seconds and the last stats lines.
$dir = Join-Path $PSScriptRoot "../windows/bin/Release/net8.0-windows"
$p = Start-Process -FilePath (Join-Path $dir "SnowGlobe.exe") -ArgumentList $AppArgs -PassThru
Start-Sleep -Seconds 4
$p.Refresh(); $t1 = @{}; $a = $p.TotalProcessorTime.TotalSeconds
$p.Threads | ForEach-Object { $t1[$_.Id] = $_.TotalProcessorTime.TotalSeconds }
Start-Sleep -Seconds $Secs
$p.Refresh(); $b = $p.TotalProcessorTime.TotalSeconds
"total pct of one core: $([math]::Round(($b-$a)/$Secs*100,1))  mem_mb: $([math]::Round($p.WorkingSet64/1MB))"
$p.Threads | ForEach-Object { $d = $_.TotalProcessorTime.TotalSeconds - $t1[$_.Id]; if ($d -gt 0.04) { "  thread $($_.Id): $([math]::Round($d/$Secs*100,1))%" } }
Stop-Process -Id $p.Id -Force
Get-Content (Join-Path $dir "data/snowglobe.log") -Tail 3
