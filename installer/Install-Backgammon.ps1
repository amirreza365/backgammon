$ErrorActionPreference = "Stop"
$PackageDirectory = Join-Path $PSScriptRoot "Backgammon"
$Executable = Join-Path $PackageDirectory "Backgammon.exe"
if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
    throw "Backgammon.exe was not found beside this installer package."
}

$InstallDirectory = Join-Path $env:LOCALAPPDATA "Programs\Backgammon"
$StartMenuDirectory = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$ShortcutPath = Join-Path $StartMenuDirectory "Backgammon.lnk"
New-Item -ItemType Directory -Force -Path $InstallDirectory | Out-Null
New-Item -ItemType Directory -Force -Path $StartMenuDirectory | Out-Null
Copy-Item -Path (Join-Path $PackageDirectory "*") -Destination $InstallDirectory -Recurse -Force

$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = Join-Path $InstallDirectory "Backgammon.exe"
$Shortcut.WorkingDirectory = $InstallDirectory
$Shortcut.Description = "Offline Backgammon"
$Shortcut.Save()

Write-Host "Backgammon installed for this Windows user."
Write-Host "Start Menu shortcut: $ShortcutPath"
Write-Host "User saves and logs: $(Join-Path $env:LOCALAPPDATA 'Backgammon')"
