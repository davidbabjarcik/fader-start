<#
  Zbalí appku do .exe (PyInstaller) a vytvorí dist\FaderStart-<verzia>.zip pre GitHub Release.
  Spustenie:  powershell -ExecutionPolicy Bypass -File .\build.ps1
  Potrebné:   pip install -r requirements.txt pyinstaller
#>
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$version = (Select-String -Path 'fader_start\__init__.py' -Pattern '__version__ = "(.+)"').Matches[0].Groups[1].Value
Write-Host "Verzia $version"

python tools\make_icons.py
python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Testy zlyhali, nebalím.' }

$common = @('--noconfirm', '--clean', '--onefile', '--icon', 'assets\icon.ico',
    '--add-data', 'assets\icon.png;assets',
    '--hidden-import', 'mido.backends.rtmidi', '--hidden-import', 'pystray._win32',
    '--collect-all', 'rtmidi',
    '--exclude-module', 'numpy', '--exclude-module', 'tkinter')

python -m PyInstaller @common --windowed --name FaderStart run_tray.py
if ($LASTEXITCODE -ne 0) { throw 'Build FaderStart.exe zlyhal.' }
python -m PyInstaller @common --console --name FaderStart-test run_test.py
if ($LASTEXITCODE -ne 0) { throw 'Build FaderStart-test.exe zlyhal.' }

$pkg = "dist\FaderStart-$version"
if (Test-Path $pkg) { Remove-Item $pkg -Recurse -Force }
New-Item -ItemType Directory -Path $pkg | Out-Null
Copy-Item dist\FaderStart.exe, dist\FaderStart-test.exe, config.json, install.ps1, install.bat,
    uninstall.ps1, uninstall.bat, README.md, CHANGELOG.md, LICENSE $pkg
$zip = "dist\FaderStart-$version.zip"
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path "$pkg\*" -DestinationPath $zip
Write-Host "Hotovo: $zip" -ForegroundColor Green
