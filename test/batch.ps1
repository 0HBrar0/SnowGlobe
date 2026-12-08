param([string[]]$Moves = @("shake", "yank", "fast"), [string]$AppArgs = "--second --quiet --seed 14", [double[]]$At = @(7.1, 7.5, 8.0, 9.5))
# Runs several play.ps1 scenes one after another and makes a half-size sheet of each. Skips a scene if the screen stays busy.
Set-Location $PSScriptRoot
foreach ($m in $Moves) {
  $global:LASTEXITCODE = 0
  $done = $false
  foreach ($try in 1..3) {
    $global:LASTEXITCODE = 0; .\play.ps1 -Name $m -Move $m -At $At -AppArgs $AppArgs
    if ($LASTEXITCODE -ne 3) { $done = $true; break }
  }
  if ($done) {
    E:\void\.tools\uv\uv.exe run --no-project --with pillow python sheet.py $m $At.Count 0 0 1660 740
    E:\void\.tools\uv\uv.exe run --no-project --with pillow python -c "from PIL import Image; im=Image.open('${m}_sheet.png'); im.resize((im.width//2, im.height//2)).save('${m}_sheet.png')"
    "done $m"
  } else { "skipped $m" }
}
