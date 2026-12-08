# Moves a test window at a steady speed and measures, from screenshots, how far the snow trails behind it.
param([string]$Predict = '1', [int]$Dx = 4, [int]$Dy = 1)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Dp { [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v); }
"@
[Dp]::SetProcessDpiAwarenessContext([IntPtr]-4) | Out-Null
$exe = Join-Path $PSScriptRoot '../windows/bin/Release/net8.0-windows/SnowGlobe.exe'
$app = Start-Process $exe -ArgumentList '--seed','14','--rigid','--test-color','--predict',$Predict,'--quit-after','16','--second' -PassThru
$f = New-Object System.Windows.Forms.Form
$f.Text = 'SnowGlobe drag test'; $f.BackColor = [System.Drawing.Color]::FromArgb(255,0,255)
$f.StartPosition = 'Manual'; $f.Location = New-Object System.Drawing.Point(200,300); $f.Size = New-Object System.Drawing.Size(900,500)
$f.TopMost = $true; $f.Show(); [System.Windows.Forms.Application]::DoEvents()
Start-Sleep -Milliseconds 2500; [System.Windows.Forms.Application]::DoEvents()

function Measure-Offset {
  # returns (snow left edge x) - (window left edge x), found in one screenshot
  $bmp = New-Object System.Drawing.Bitmap 2560, 1440
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen(0,0,0,0,$bmp.Size); $g.Dispose()
  $wx = -1; $wy = -1
  for ($y = 100; $y -lt 1300 -and $wy -lt 0; $y += 4) { for ($x = 0; $x -lt 2560; $x += 6) { $c = $bmp.GetPixel($x,$y); if ($c.R -gt 240 -and $c.G -lt 20 -and $c.B -gt 240) { $wx = $x; $wy = $y; break } } }
  if ($wy -lt 0) { $bmp.Dispose(); return $null }
  $yy = $wy + 40
  while ($wx -gt 0) { $c = $bmp.GetPixel($wx-1,$yy); if ($c.R -gt 240 -and $c.G -lt 20 -and $c.B -gt 240) { $wx-- } else { break } }
  # go up from the client area until the green test snow starts
  $top = $wy; $found = $false
  while ($top -gt 1 -and ($wy - $top) -lt 140) { $top--; $c = $bmp.GetPixel([Math]::Min(2550,$wx+300),$top); if ($c.G -gt 200 -and $c.R -lt 60 -and $c.B -lt 60) { $found = $true; break } }
  $best = $null
  if ($found) {
    foreach ($row in 1..3) {
      $sy = $top - $row
      for ($x = [Math]::Max(0, $wx - 120); $x -lt [Math]::Min(2559, $wx + 200); $x++) { $c = $bmp.GetPixel($x,$sy); if ($c.R -lt 60 -and $c.G -gt 200 -and $c.B -lt 60) { if ($null -eq $best -or $x -lt $best) { $best = $x }; break } }
    }
  }
  $bmp.Dispose()
  if ($null -eq $best) { return $null }
  return [pscustomobject]@{ WinX = $wx; Top = $top; SnowX = $best; Offset = $best - $wx }
}

$static = Measure-Offset
"static: $($static | ConvertTo-Json -Compress)"
$mover = Start-Process pwsh -ArgumentList '-NoProfile','-File',(Join-Path $PSScriptRoot 'mover.ps1'),'-Hwnd',$f.Handle.ToInt64(),'-Dx',$Dx,'-Dy',$Dy,'-Count',75 -PassThru -WindowStyle Hidden
Start-Sleep -Milliseconds 900
$res = @()
$tries = 0
while (-not $mover.HasExited -and $res.Count -lt 8 -and $tries -lt 40) { $tries++; $m = Measure-Offset; if ($m) { $res += $m; "moving: winX $($m.WinX) snowX $($m.SnowX) offset $($m.Offset) (lag $($m.Offset - $static.Offset) px)" } }
$f.Close()
if (-not $app.HasExited) { Stop-Process -Id $app.Id }
