$ErrorActionPreference = "SilentlyContinue"

try {
    Invoke-RestMethod -Uri "http://127.0.0.1:48621/control" -Method Post -ContentType "application/json" -Body '{"action":"quit"}' -TimeoutSec 2 | Out-Null
} catch {}

foreach ($lnk in @(
    (Join-Path ([Environment]::GetFolderPath("Programs")) "Stream Society.lnk"),
    (Join-Path ([Environment]::GetFolderPath("Desktop")) "Stream Society.lnk"),
    (Join-Path ([Environment]::GetFolderPath("Programs")) "StealthTube.lnk"),
    (Join-Path ([Environment]::GetFolderPath("Desktop")) "StealthTube.lnk")
)) {
    if (Test-Path $lnk) { Remove-Item $lnk -Force }
}

Remove-Item -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamSociety" -Recurse -Force
Remove-Item -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\StealthTube" -Recurse -Force
Write-Host "Stream Society shortcuts and Windows registration removed."
