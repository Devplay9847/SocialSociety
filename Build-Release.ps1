param(
    [switch]$SkipStandaloneOneFile,
    [switch]$Sign,
    [string]$Thumbprint = "",
    [string]$PfxPath = "",
    [string]$PfxPassword = ""
)

$ErrorActionPreference = "Stop"

$RootDir = "C:\Users\Devendra\StealthTube"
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

# Create portable ZIP archive for clean distribution
$zipPath = Join-Path $ReleaseDir "StreamSociety-win64-1.0.1.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Compress-Archive -Path $oneDirTarget -DestinationPath $zipPath -CompressionLevel Optimal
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

# 4. Standalone --onefile binary at project root (hardened with custom bootloader, --noupx, version resource, manifest)
if (-not $SkipStandaloneOneFile) {
    Write-Host "Building hardened standalone StreamSociety.exe..."
    & $PyInstallerExe @commonArgs --onefile --distpath $RootDir (Join-Path $RootDir "desktop\app.py")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller --onefile build failed" }
}

# 5. Optional Authenticode Signing
if ($Sign) {
    $signScript = Join-Path $RootDir "Sign-Release.ps1"
    & $signScript -Thumbprint $Thumbprint -PfxPath $PfxPath -PfxPassword $PfxPassword
}

Write-Host "Build-Release complete."
