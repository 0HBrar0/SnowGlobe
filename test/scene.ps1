param([double]$Secs = 12, [string]$Move = "none", [double]$MoveAt = 5, [int]$X = 300, [int]$Y = 500, [switch]$Floor)
# Two test windows (white and dark) that never take focus. $Move: none | glide | fast | yank | shake
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing, System.ComponentModel.Primitives, System.Windows.Forms.Primitives, System.Drawing.Primitives, System.Runtime.InteropServices @"
using System; using System.Windows.Forms; using System.Runtime.InteropServices;
public class QuietForm : Form {
  protected override bool ShowWithoutActivation { get { return true; } }
  protected override CreateParams CreateParams { get { var p = base.CreateParams; p.ExStyle |= 0x08000000; return p; } }
  [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
}
"@
[QuietForm]::SetProcessDpiAwarenessContext([IntPtr]-4) | Out-Null
function New-Win($title, $color, $x, $y, $w, $h) {
  $f = New-Object QuietForm
  $f.Text = $title; $f.BackColor = $color; $f.StartPosition = 'Manual'
  $f.Location = New-Object System.Drawing.Point($x, $y); $f.Size = New-Object System.Drawing.Size($w, $h)
  $f.TopMost = $true; $f.Show(); $f
}
$bw = 1680; $bx = $X - 60
if ($Floor) { $wa = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea; $Y = $wa.Bottom - 640; $X = 500; $bx = 0; $bw = $wa.Width }
$back = New-Win "SnowGlobe test backdrop" ([System.Drawing.Color]::FromArgb(70, 96, 128)) $bx ($Y - 160) $bw 800
$a = New-Win "SnowGlobe test white" ([System.Drawing.Color]::White) $X $Y 700 420
$b = New-Win "SnowGlobe test dark" ([System.Drawing.Color]::FromArgb(24, 26, 32)) ($X + 820) ($Y + 160) 700 380
[QuietForm]::SetWindowPos($back.Handle, $b.Handle, 0, 0, 0, 0, 0x13) | Out-Null
[QuietForm]::SetWindowPos($back.Handle, $a.Handle, 0, 0, 0, 0, 0x13) | Out-Null
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$ax = $X; $ay = $Y
while ($sw.Elapsed.TotalSeconds -lt $Secs) {
  [System.Windows.Forms.Application]::DoEvents()
  $t = $sw.Elapsed.TotalSeconds - $MoveAt
  if ($t -ge 0) {
    $nx = $ax; $ny = $ay
    switch ($Move) {
      "glide" { if ($t -lt 3) { $nx = $X + [int](120 * $t) } else { $nx = $X + 360 } }
      "fast"  { if ($t -lt 0.5) { $nx = $X + [int](2400 * $t) } else { $nx = $X + 1200 } }
      "yank"  { if ($t -lt 0.25) { $ny = $Y + [int](2000 * $t) } else { $ny = $Y + 500 } }
      "shake" { if ($t -lt 1.2) { $nx = $X + [int](140 * [math]::Sin($t * 38)) } else { $nx = $X } }
    }
    if ($nx -ne $ax -or $ny -ne $ay) { $ax = $nx; $ay = $ny; [QuietForm]::SetWindowPos($a.Handle, [IntPtr]::Zero, $ax, $ay, 0, 0, 0x15) | Out-Null }
  }
  Start-Sleep -Milliseconds 4
}
$a.Close(); $b.Close(); $back.Close()
