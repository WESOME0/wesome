# Скачивает готовые этикетки и фото упаковок с GitHub и раскладывает их по папкам в текущей папке (ALL STUFF).
$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; Write-Host 'Skachivayu (1-3 min)...'; $z="$env:TEMP\yildiz.zip"; $t="$env:TEMP\yildiz_x"
Invoke-WebRequest 'https://github.com/wesome0/wesome/archive/refs/heads/claude/clever-meitner-z6d9fb.zip' -OutFile $z
if (Test-Path $t) { Remove-Item $t -Recurse -Force }; Expand-Archive $z $t
$a=(Get-ChildItem $t)[0].FullName + '\deploy\assets'
$map=@{
 'labels\drum120'='Etiketki\Bochki 120 kg'; 'labels\ibc'='Etiketki\IBC 1000 kg'; 'labels\dye'='Etiketki\Krasiteli (korobki)'; 'labels\original'='Etiketki\Original (CAUSTIC, CREORA)';
 'renders\drum120'='Bochki i kanistry\Bochki 120 kg'; 'renders\ibc'='Bochki i kanistry\IBC 1000 kg'; 'renders\dye'='Krasiteli\Korobki 25 kg'; 'renders\original'='Korobki i meshki (original)';
 'labels\bags'='Etiketki\Meshki'; 'renders\bags'='Korobki i meshki (original)\Meshki'
}
foreach ($k in $map.Keys) { $d=Join-Path (Get-Location) $map[$k]; New-Item -ItemType Directory -Force $d | Out-Null; Copy-Item "$a\$k\*.png" $d -Force; Write-Host "OK  $($map[$k])" }
Remove-Item $z,$t -Recurse -Force; Write-Host 'Gotovo'
