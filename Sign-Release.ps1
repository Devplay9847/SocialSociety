param(
    [string]$Thumbprint = "",
    [string]$PfxPath = "",
    [string]$PfxPassword = "",
    [string]$TimestampUrl = "http://timestamp.digicert.com",
    [string[]]$Targets = @()
)

$ErrorActionPreference = "Stop"

function Find-SignTool {
    $cmd = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $kits = "C:\Program Files (x86)\Windows Kits\10\bin"
    if (Test-Path $kits) {
        $found = Get-ChildItem $kits -Filter "signtool.exe" -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match '\\x64\\' } |
            Sort-Object FullName -Descending |
            Select-Object -First 1
        if ($found) { return $found.FullName }
    }
    return $null
}

$signTool = Find-SignTool
if (-not $signTool) {
    throw "signtool.exe not found. Install Windows SDK Signing Tools (e.g. winget install Microsoft.WindowsSDK.10.0.22621) and re-run."
}

if (-not $Targets -or $Targets.Count -eq 0) {
    $appVer = (Get-Content (Join-Path $PSScriptRoot "VERSION") -Raw).Trim()
    $candidates = @(
        (Join-Path $PSScriptRoot "StreamSociety.exe"),
        (Join-Path $PSScriptRoot "release\StreamSociety\StreamSociety.exe"),
        (Join-Path $PSScriptRoot "release\StreamSociety-Setup-$appVer.exe")
    )
    $Targets = $candidates | Where-Object { Test-Path $_ }
}

if (-not $Targets -or $Targets.Count -eq 0) {
    throw "No target PE binaries found to sign."
}

if (-not $Thumbprint -and -not $PfxPath) {
    $autoCert = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert -ErrorAction SilentlyContinue |
        Where-Object { $_.NotAfter -gt (Get-Date) } |
        Select-Object -First 1
    if ($autoCert) {
        $Thumbprint = $autoCert.Thumbprint
        Write-Host "Using valid Code Signing cert from CurrentUser\My: $($autoCert.Subject)"
    } else {
        throw "No Code Signing certificate specified or found in Cert:\CurrentUser\My. Provide -Thumbprint or -PfxPath from a trusted CA."
    }
}

foreach ($file in $Targets) {
    Write-Host "Signing $file ..."
    $argsList = @("sign", "/fd", "SHA256", "/tr", $TimestampUrl, "/td", "SHA256", "/v")
    if ($PfxPath) {
        $argsList += @("/f", $PfxPath)
        if ($PfxPassword) { $argsList += @("/p", $PfxPassword) }
    } else {
        $argsList += @("/sha1", $Thumbprint)
    }
    $argsList += $file

    & $signTool @argsList
    if ($LASTEXITCODE -ne 0) {
        throw "signtool failed for $file with exit code $LASTEXITCODE"
    }

    $sig = Get-AuthenticodeSignature -FilePath $file
    Write-Host "Result for ${file}: Status=$($sig.Status), Subject=$($sig.SignerCertificate.Subject)"
}
