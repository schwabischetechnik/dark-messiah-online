$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
python -m pip install pyinstaller==6.22.3
if ($LASTEXITCODE) { throw 'PyInstaller installation failed' }
python -m PyInstaller --clean --noconfirm --onedir --windowed --name DMOnline --paths werkzeuge --icon windows/crest.ico --add-data "windows/header.png:." --add-data "windows/crest.ico:." windows/app.py
if ($LASTEXITCODE) { throw 'Packaging failed' }
$pythonRoot = python -c "import sys; print(sys.base_prefix)"
Copy-Item "$pythonRoot/LICENSE.txt" 'dist/DMOnline/PYTHON-LICENSE.txt'
$compiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (!(Test-Path $compiler)) {
    choco install innosetup -y --no-progress
    if ($LASTEXITCODE) { throw 'Inno Setup unavailable' }
}
& $compiler windows/setup.iss
if ($LASTEXITCODE) { throw 'Setup build failed' }
function Run-Checked($exe, $options) {
    $proc = Start-Process -FilePath $exe -ArgumentList $options -PassThru
    if (!$proc.WaitForExit(90000)) { throw "Timeout: $exe" }
    if ($proc.ExitCode -ne 0) { throw "Failed: $exe" }
}
$setup = (Resolve-Path release/Dark-Messiah-Online-Setup.exe).Path
$dir = "$env:LOCALAPPDATA\Programs\DarkMessiahOnline"
if (Test-Path $dir) { throw 'Run this test only on a fresh machine' }
Run-Checked $setup '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
Run-Checked "$dir\DMOnline.exe" '--smoke'
Run-Checked "$dir\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
if (Test-Path "$dir\DMOnline.exe") { throw 'Uninstall incomplete' }
$hash = (Get-FileHash $setup -Algorithm SHA256).Hash.ToLower()
"$hash  Dark-Messiah-Online-Setup.exe" | Set-Content release/SHA256SUMS.txt -Encoding ascii
