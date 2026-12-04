# Gera o Guardiao.exe e instala em %LOCALAPPDATA%\Programs\Guardiao, com atalho na area de
# trabalho e no menu Iniciar. Rodar de qualquer pasta:
#   powershell -ExecutionPolicy Bypass -File "guardiao\interface\build.ps1"
# Precisa: pip install pyside6 pyinstaller pillow
$ErrorActionPreference = 'Stop'
$py    = 'C:\Users\Pc\AppData\Local\Programs\Python\Python312\python.exe'
$aqui  = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest  = Join-Path $env:LOCALAPPDATA 'Programs'
$work  = Join-Path $env:TEMP 'guardiao-build'
$exe   = Join-Path $dest 'Guardiao\Guardiao.exe'

# Fecha o Guardiao instalado, senao os arquivos ficam presos
Get-Process Guardiao -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 800

New-Item -ItemType Directory -Force $work | Out-Null
$png = Join-Path $work 'guardiao.png'
& $py -I (Join-Path $aqui 'guardiao.py') --painel --icone $png
if (-not (Test-Path $png)) { throw 'icone nao foi gerado' }

& $py -m PyInstaller --noconfirm --clean --windowed --onedir --name Guardiao `
    --icon $png --distpath $dest --workpath $work --specpath $work `
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets `
    --exclude-module PySide6.QtQuick --exclude-module PySide6.QtQml --exclude-module PySide6.Qt3DCore `
    --exclude-module PySide6.QtCharts --exclude-module PySide6.QtPdf --exclude-module tkinter `
    --add-data "$(Join-Path $aqui 'voz_worker.py');." `
    --add-data "$(Join-Path (Split-Path (Split-Path $aqui)) 'tools\voz\pronuncia.py');." `
    (Join-Path $aqui 'guardiao.py')
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falhou ($LASTEXITCODE)" }

$sh = New-Object -ComObject WScript.Shell
foreach ($lnk in @(
    (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Guardião.lnk'),
    (Join-Path ([Environment]::GetFolderPath('Programs')) 'Guardião.lnk'))) {
    $s = $sh.CreateShortcut($lnk)
    $s.TargetPath = $exe
    $s.WorkingDirectory = Split-Path $exe
    $s.IconLocation = "$exe,0"
    $s.Description = 'Guardião da prova'
    $s.Save()
}
$mb = [math]::Round(((Get-ChildItem (Split-Path $exe) -Recurse | Measure-Object Length -Sum).Sum / 1MB), 0)
"Instalado: $exe ($mb MB)"
