# Grava so a janela do Profit da prova (Windows Graphics Capture + NVENC), ate a hora de parar.
# Grava mesmo com outras janelas na frente; minimizado, o video congela no ultimo quadro.
# Se o Profit fechar e abrir de novo, comeca outro arquivo. Prototipo do FR-008 (SPEC_GUARDIAO.md).
# Uso: powershell -NoProfile -WindowStyle Hidden -File gravar_profit.ps1 [-Ate 12:05]
param([string]$Ate = "12:05")

$ErrorActionPreference = "Stop"
$fim = [datetime]::ParseExact($Ate, "HH:mm", $null)
$dir = Join-Path $PSScriptRoot ("dias\{0:yyyy-MM-dd}" -f (Get-Date))
New-Item -ItemType Directory -Force $dir | Out-Null
$log = Join-Path $dir "gravar_profit.log"
$ffmpeg = (Get-Command ffmpeg).Source

function Write-Log($msg) { Add-Content -Path $log -Value ("{0:HH:mm:ss} {1}" -f (Get-Date), $msg) -Encoding utf8 }

Write-Log "inicio, para as $Ate"
while ((Get-Date) -lt $fim) {
    $p = Get-Process profitchart -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -like "*Profit_profitprova*" -and $_.MainWindowHandle -ne 0 } |
        Select-Object -First 1
    if (-not $p) { Start-Sleep 5; continue }

    $hwnd = $p.MainWindowHandle.ToInt64()
    $seg = [int]($fim - (Get-Date)).TotalSeconds
    $out = Join-Path $dir ("profit_{0:HHmmss}.mkv" -f (Get-Date))
    $filtro = "gfxcapture=hwnd=${hwnd}:max_framerate=30,hwdownload,format=bgra,scale=trunc(iw/2)*2:trunc(ih/2)*2"
    Write-Log "gravando $out (pid do Profit $($p.Id), $seg s)"
    $argumentos = "-hide_banner -loglevel error -filter_complex `"$filtro`" -t $seg -c:v hevc_nvenc -b:v 8M -pix_fmt yuv420p `"$out`""
    $f = Start-Process $ffmpeg -ArgumentList $argumentos -WindowStyle Hidden -Wait -PassThru `
        -RedirectStandardError ($out -replace '\.mkv$', '.log')
    Write-Log "ffmpeg saiu (codigo $($f.ExitCode))"
    Start-Sleep 5
}
Write-Log "fim"
