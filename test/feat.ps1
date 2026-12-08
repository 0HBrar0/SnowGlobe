param([string]$Name, [string]$Do = "", [string]$On = "", [double[]]$At = @(8), [int]$CropW = 2560, [int]$CropH = 848)
# One feature run on the floor scene, then a half-size sheet of the shots.
Set-Location $PSScriptRoot
$a = "--second --quiet --seed 14"
if ($On) { $a += " --on $On" }
if ($Do) { $a += " --do $Do" }
$global:LASTEXITCODE = 0
.\play.ps1 -Name $Name -At $At -AppArgs $a -Floor | Select-Object -Last 1
if ($LASTEXITCODE -eq 3) { "skipped $Name"; return }
E:\void\.tools\uv\uv.exe run --no-project --with pillow python sheet.py $Name $At.Count 0 0 $CropW $CropH 2>&1 | Select-Object -Last 1
E:\void\.tools\uv\uv.exe run --no-project --with pillow python -c "from PIL import Image; im=Image.open('${Name}_sheet.png'); im.resize((im.width//2, im.height//2)).save('${Name}_sheet.png')"
