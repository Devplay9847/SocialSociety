param(
    [string]$Version = ""
)

$ErrorActionPreference = "Stop"
$RootDir = $PSScriptRoot
$VersionFile = Join-Path $RootDir "VERSION"

if (-not $Version) {
    $current = (Get-Content $VersionFile -Raw).Trim()
    $parts = $current.Split(".")
    if ($parts.Count -ne 3) { throw "Expected X.Y.Z in VERSION, got '$current'" }
    $Version = "$($parts[0]).$($parts[1]).$([int]$parts[2] + 1)"
}

if ($Version -notmatch '^\d+\.\d+\.\d+$') {
    throw "Version must be semantic X.Y.Z (e.g. 1.0.2), got '$Version'"
}

$p = $Version.Split(".")
$vTuple = "$($p[0]), $($p[1]), $($p[2]), 0"
$vFour = "$Version.0"

Set-Content -Path $VersionFile -Value $Version -Encoding Ascii

# 1. extension/manifest.json
$extPath = Join-Path $RootDir "extension\manifest.json"
(Get-Content $extPath -Raw) -replace '"version":\s*"\d+\.\d+\.\d+"', "`"version`": `"$Version`"" | Set-Content -Path $extPath -NoNewline -Encoding UTF8

# 2. build/version_info.txt
$viPath = Join-Path $RootDir "build\version_info.txt"
$vi = Get-Content $viPath -Raw
$vi = $vi -replace 'filevers=\([^)]+\)', "filevers=($vTuple)"
$vi = $vi -replace 'prodvers=\([^)]+\)', "prodvers=($vTuple)"
$vi = $vi -replace "StringStruct\('FileVersion',\s*'[^']+'\)", "StringStruct('FileVersion', '$vFour')"
$vi = $vi -replace "StringStruct\('ProductVersion',\s*'[^']+'\)", "StringStruct('ProductVersion', '$vFour')"
Set-Content -Path $viPath -Value $vi -NoNewline -Encoding UTF8

# 3. build/app.manifest
$amPath = Join-Path $RootDir "build\app.manifest"
(Get-Content $amPath -Raw) -replace 'version="\d+\.\d+\.\d+\.\d+"', "version=`"$vFour`"" | Set-Content -Path $amPath -NoNewline -Encoding UTF8

# 4. installer/StreamSociety.iss
$issPath = Join-Path $RootDir "installer\StreamSociety.iss"
$iss = Get-Content $issPath -Raw
$iss = $iss -replace '#define MyAppVersion "\d+\.\d+\.\d+"', "#define MyAppVersion `"$Version`""
$iss = $iss -replace 'VersionInfoVersion=\d+\.\d+\.\d+\.\d+', "VersionInfoVersion=$vFour"
Set-Content -Path $issPath -Value $iss -NoNewline -Encoding UTF8

# 5. desktop/app.py fallback
$appPath = Join-Path $RootDir "desktop\app.py"
(Get-Content $appPath -Raw) -replace 'APP_VERSION = "\d+\.\d+\.\d+"', "APP_VERSION = `"$Version`"" | Set-Content -Path $appPath -NoNewline -Encoding UTF8

Write-Host "Updated version to $Version ($vFour) across VERSION, extension, PE info, manifest, Inno Setup, and app.py."
