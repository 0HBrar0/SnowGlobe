param([int[]]$Tabs = @(0, 1, 2))
# Opens the menu on each tab at a fixed place and saves a picture of just the menu window.
Set-Location $PSScriptRoot
$dir = Join-Path $PSScriptRoot "../windows/bin/Release/net8.0-windows"
$exe = Join-Path $dir "SnowGlobe.exe"
foreach ($t in $Tabs) {
  $rect = Join-Path $dir "data/menu_rect.txt"
  Remove-Item $rect -ErrorAction SilentlyContinue
  $a = "--second --quiet --menu --on nosanta"
  if ($t -gt 0) { $a += " --tab$t" }
  $p = Start-Process -FilePath $exe -ArgumentList $a -PassThru
  Start-Sleep -Seconds 4
  if (Test-Path $rect) {
    $r = (Get-Content $rect) -split ' ' | ForEach-Object { [int]$_ }
    .\shot.ps1 -Out (Join-Path $PSScriptRoot "menu$t.png") -X $r[0] -Y $r[1] -W $r[2] -H $r[3]
    "tab $t ok"
  } else { "tab $t no menu" }
  Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
  Start-Sleep -Milliseconds 600
}
E:\void\.tools\uv\uv.exe run --no-project --with pillow python -c "
from PIL import Image
ims=[Image.open(f'menu{t}.png').convert('RGB') for t in [$($Tabs -join ',')]]
w,h=ims[0].size
out=Image.new('RGB',(w*len(ims),h))
for i,im in enumerate(ims): out.paste(im,(i*w,0))
out.save('menu_sheet.png')"
