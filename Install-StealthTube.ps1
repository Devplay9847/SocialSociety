param(
    [switch]$NoLaunch
)

$ErrorActionPreference = "Stop"

$AppDir = "C:\Users\Devendra\StealthTube"
$ExePath = Join-Path $AppDir "StreamSociety.exe"
$IconPath = Join-Path $AppDir "desktop\app_logo.ico"

if (!(Test-Path $ExePath)) {
    throw "StreamSociety.exe not found at $ExePath"
}

$WshShell = New-Object -ComObject WScript.Shell
$ProgramsDir = [Environment]::GetFolderPath("Programs")
$DesktopDir = [Environment]::GetFolderPath("Desktop")

# Remove legacy StealthTube shortcuts & registration cleanly
foreach ($legacyLnk in @(
    (Join-Path $ProgramsDir "StealthTube.lnk"),
    (Join-Path $DesktopDir "StealthTube.lnk")
)) {
    if (Test-Path $legacyLnk) { Remove-Item $legacyLnk -Force -ErrorAction SilentlyContinue }
}
Remove-Item -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\StealthTube" -Recurse -Force -ErrorAction SilentlyContinue

# 1. Start Menu shortcut
$StartMenuLnk = Join-Path $ProgramsDir "Stream Society.lnk"
$scStart = $WshShell.CreateShortcut($StartMenuLnk)
$scStart.TargetPath = $ExePath
$scStart.WorkingDirectory = $AppDir
$scStart.IconLocation = $IconPath
$scStart.Description = "Stream Society Ghost YouTube Player"
$scStart.Save()

# 2. Desktop shortcut
$DesktopLnk = Join-Path $DesktopDir "Stream Society.lnk"
$scDesk = $WshShell.CreateShortcut($DesktopLnk)
$scDesk.TargetPath = $ExePath
$scDesk.WorkingDirectory = $AppDir
$scDesk.IconLocation = $IconPath
$scDesk.Description = "Stream Society Ghost YouTube Player"
$scDesk.Save()

# 3. Register in Windows Apps & Features (Current User)
$UninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\StreamSociety"
New-Item -Path $UninstallKey -Force | Out-Null
$appVer = (Get-Content (Join-Path $AppDir "VERSION") -Raw).Trim()
Set-ItemProperty -Path $UninstallKey -Name "DisplayName" -Value "Stream Society"
Set-ItemProperty -Path $UninstallKey -Name "DisplayVersion" -Value $appVer
Set-ItemProperty -Path $UninstallKey -Name "Publisher" -Value "Devendra Kumar"
Set-ItemProperty -Path $UninstallKey -Name "DisplayIcon" -Value $IconPath
Set-ItemProperty -Path $UninstallKey -Name "InstallLocation" -Value $AppDir
Set-ItemProperty -Path $UninstallKey -Name "UninstallString" -Value "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$AppDir\Uninstall-StealthTube.ps1`""
Set-ItemProperty -Path $UninstallKey -Name "NoModify" -Value 1 -Type DWord
Set-ItemProperty -Path $UninstallKey -Name "NoRepair" -Value 1 -Type DWord

Write-Host "Installed Start Menu shortcut: $StartMenuLnk"
Write-Host "Installed Desktop shortcut:    $DesktopLnk"
Write-Host "Registered Windows App entry:  Stream Society"

if (-not $NoLaunch) {
    Start-Process -FilePath $ExePath
    Write-Host "Launched StreamSociety.exe"
}
