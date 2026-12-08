param([long]$Hwnd, [int]$Dx = 14, [int]$Dy = 5, [int]$Count = 90, [int]$X0 = 200, [int]$Y0 = 300)
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Mv {
  [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
  [DllImport("dwmapi.dll")] public static extern int DwmFlush();
  public static void Run(IntPtr h, int x, int y, int dx, int dy, int n) {
    for (int i = 0; i < n; i++) { DwmFlush(); x += dx; y += dy; SetWindowPos(h, IntPtr.Zero, x, y, 0, 0, 0x1 | 0x4 | 0x10); }
  }
}
"@
[Mv]::SetProcessDpiAwarenessContext([IntPtr]-4) | Out-Null
[Mv]::Run([IntPtr]$Hwnd, $X0, $Y0, $Dx, $Dy, $Count)
