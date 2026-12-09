param(
    [switch]$SkipStandaloneOneFile,
    [switch]$Sign,
    [string]$Thumbprint = "",
    [string]$PfxPath = "",
    [string]$PfxPassword = ""
)

$ErrorActionPreference = "Stop"

$RootDir = $PSScriptRoot
$AppVersion = (Get-Content (Join-Path $RootDir "VERSION") -Raw).Trim()
$PythonExe = Join-Path $RootDir ".venv\Scripts\python.exe"
$PyInstallerExe = Join-Path $RootDir ".venv\Scripts\pyinstaller.exe"
$ReleaseDir = Join-Path $RootDir "release"
$WorkDir = Join-Path $RootDir "build"
$IconPath = Join-Path $RootDir "desktop\app_logo.ico"
$PngPath = Join-Path $RootDir "desktop\app_logo.png"
$VersionFile = Join-Path $WorkDir "version_info.txt"
$ManifestFile = Join-Path $WorkDir "app.manifest"

New-Item -ItemType Directory -Path $ReleaseDir -Force | Out-Null

# 0. Ensure no running instance holds file locks
try {
    Invoke-RestMethod -Uri "http://127.0.0.1:48621/control" -Method Post -ContentType "application/json" -Body '{"action":"quit"}' -TimeoutSec 2 | Out-Null
} catch {}
Start-Sleep -Milliseconds 500
Get-Process -Name "StreamSociety","StealthTube" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

# 1. Syntax checks
Write-Host "Running Python & Extension checks..."
Get-ChildItem (Join-Path $RootDir "desktop") -Filter "*.py" | ForEach-Object {
    & $PythonExe -m py_compile $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "py_compile failed on $($_.FullName)" }
}

$commonArgs = @(
    "--noconfirm",
    "--clean",
    "--noconsole",
    "--noupx",
    "--name", "StreamSociety",
    "--workpath", $WorkDir,
    "--specpath", $WorkDir,
    "--paths", (Join-Path $RootDir "desktop"),
    "--icon", $IconPath,
    "--version-file", $VersionFile,
    "--manifest", $ManifestFile,
    "--add-data", "$IconPath;.",
    "--add-data", "$PngPath;."
)

# 2. Recommended Clean Distribution (--onedir, avoids %TEMP% self-extracting SFX packer)
Write-Host "Building hardened --onedir release..."
$oneDirTarget = Join-Path $ReleaseDir "StreamSociety"
if (Test-Path $oneDirTarget) { Remove-Item $oneDirTarget -Recurse -Force }
& $PyInstallerExe @commonArgs --onedir --distpath $ReleaseDir (Join-Path $RootDir "desktop\app.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller --onedir build failed" }

# Include itch.io manifest and .NET loadFromRemoteSources config inside the portable --onedir folder
Copy-Item (Join-Path $RootDir "installer\.itch.toml") (Join-Path $oneDirTarget ".itch.toml") -Force
Copy-Item (Join-Path $RootDir "installer\StreamSociety.exe.config") (Join-Path $oneDirTarget "StreamSociety.exe.config") -Force

# Create portable ZIP archive for clean distribution (root contents including .itch.toml for itch.io / butler / SourceForge)
$zipPath = Join-Path $ReleaseDir "StreamSociety-win64-$AppVersion.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
& $PythonExe -c "
import os, zipfile
src = r'$oneDirTarget'
dst = r'$zipPath'
with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zf:
    for root, _, files in os.walk(src):
        for fn in files:
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, src)
            zf.write(full, rel)
print('Packed ZIP entries:', sum(1 for _ in zipfile.ZipFile(dst).namelist()))
"
if ($LASTEXITCODE -ne 0) { throw "ZIP packaging failed" }
Write-Host "Built portable zip: $zipPath"

# 3. Optional Inno Setup Installer (if Inno Setup 6 is installed)
$iscc = @(
    (Get-Command iscc.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue),
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1

if ($iscc) {
    Write-Host "Building Inno Setup installer with $iscc ..."
    & $iscc (Join-Path $RootDir "installer\StreamSociety.iss")
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed" }
} else {
    Write-Host "Inno Setup (ISCC.exe) not installed; skipped .exe installer creation (script ready at installer\StreamSociety.iss)."
}

# 4. Standalone --onefile binary at project root AND clean single-file portable copy in release\
$portableExe = Join-Path $ReleaseDir "StreamSociety-Portable-$AppVersion.exe"
if (-not $SkipStandaloneOneFile) {
    Write-Host "Building hardened standalone StreamSociety.exe..."
    & $PyInstallerExe @commonArgs --onefile --distpath $RootDir (Join-Path $RootDir "desktop\app.py")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller --onefile build failed" }
    Copy-Item (Join-Path $RootDir "StreamSociety.exe") $portableExe -Force
    Write-Host "Built single-file portable EXE: $portableExe"
}

# 5. Optional Authenticode Signing
if ($Sign) {
    $signScript = Join-Path $RootDir "Sign-Release.ps1"
    & $signScript -Thumbprint $Thumbprint -PfxPath $PfxPath -PfxPassword $PfxPassword
}

# 6. Write SHA256SUMS.txt for SourceForge / GitHub / itch.io checksum verification
$sumTargets = @(
    (Join-Path $ReleaseDir "StreamSociety-Setup-$AppVersion.exe"),
    $portableExe,
    (Join-Path $ReleaseDir "StreamSociety-win64-$AppVersion.zip")
) | Where-Object { Test-Path $_ }
$sumLines = $sumTargets | ForEach-Object {
    $h = (Get-FileHash $_ -Algorithm SHA256).Hash.ToLowerInvariant()
    "$h  $(Split-Path $_ -Leaf)"
}
$sumPath = Join-Path $ReleaseDir "SHA256SUMS.txt"
Set-Content -Path $sumPath -Value $sumLines -Encoding Ascii
Write-Host "Wrote checksums: $sumPath"

Write-Host "Build-Release complete."
