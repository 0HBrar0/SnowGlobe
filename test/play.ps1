param([string]$Name = "play", [string]$Move = "none", [string]$AppArgs = "--second --quiet --seed 14", [double[]]$At = @(4), [double]$MoveAt = 5,
      [int]$X = 250, [int]$Y = 380, [int]$W = 1660, [int]$H = 740, [double]$Secs = 0, [switch]$Floor, [int]$SceneY = 500)
# Opens the two test windows, runs the app, takes screenshots at the given times (seconds after the app starts).
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Fs {
  [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Rt, B; }
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
  [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);
  public static bool Busy() { SetProcessDpiAwarenessContext((IntPtr)(-4)); R r; GetWindowRect(GetForegroundWindow(), out r);
    return r.L <= 0 && r.T <= 0 && r.Rt >= GetSystemMetrics(0) && r.B >= GetSystemMetrics(1); }
}
"@
$waited = 0; while ([Fs]::Busy() -and $waited -lt 100) { Start-Sleep 5; $waited += 5 }
if ([Fs]::Busy()) { "BUSY: something is fullscreen, test skipped"; exit 3 }
$exe = Join-Path $PSScriptRoot "../windows/bin/Release/net8.0-windows/SnowGlobe.exe"
if ($Secs -eq 0) { $Secs = ($At | Measure-Object -Maximum).Maximum + 3 }
$sa = @("-NoProfile", "-WindowStyle", "Hidden", "-File", (Join-Path $PSScriptRoot "scene.ps1"), "-Secs", ($Secs + 2), "-Move", $Move, "-MoveAt", ($MoveAt + 1.5), "-Y", $SceneY); if ($Floor) { $sa += "-Floor" }
$scene = Start-Process pwsh -ArgumentList $sa -PassThru -WindowStyle Hidden
Start-Sleep -Milliseconds 1500
if ($Floor) { $X = 0; $W = [Fs]::GetSystemMetrics(0); $H = 848; $Y = [Fs]::GetSystemMetrics(1) - $H }
$p = Start-Process -FilePath $exe -ArgumentList $AppArgs -PassThru
$sw = [System.Diagnostics.Stopwatch]::StartNew(); $i = 0
foreach ($t in $At) {
  $wait = $t - $sw.Elapsed.TotalSeconds; if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
  & (Join-Path $PSScriptRoot "shot.ps1") -Out (Join-Path $PSScriptRoot "$Name$i.png") -X $X -Y $Y -W $W -H $H; $i++
}
$p.Refresh(); "cpu_s=$([math]::Round($p.TotalProcessorTime.TotalSeconds,2)) over $([math]::Round($sw.Elapsed.TotalSeconds,1)) s"
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
$scene.WaitForExit(8000) | Out-Null
if (-not $scene.HasExited) { Stop-Process -Id $scene.Id -Force }
