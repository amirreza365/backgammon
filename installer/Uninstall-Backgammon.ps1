$ErrorActionPreference = "Stop"
$InstallDirectory = Join-Path $env:LOCALAPPDATA "Programs\Backgammon"
$ExpectedDirectory = [System.IO.Path]::GetFullPath(
    (Join-Path $env:LOCALAPPDATA "Programs\Backgammon")
).TrimEnd([System.IO.Path]::DirectorySeparatorChar)
$ResolvedDirectory = [System.IO.Path]::GetFullPath($InstallDirectory).TrimEnd(
    [System.IO.Path]::DirectorySeparatorChar
)
if ($ResolvedDirectory -ne $ExpectedDirectory -or $ResolvedDirectory -eq $env:LOCALAPPDATA) {
    throw "Refusing to remove an unexpected installation path."
}

$confirmation = Read-Host "Remove the installed application files and Start Menu shortcut? Saved games and logs will remain. [y/N]"
if ($confirmation -notin @("y", "Y")) {
    Write-Host "Uninstall cancelled."
    exit 0
}

$ShortcutPath = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Backgammon.lnk"
if (Test-Path -LiteralPath $ShortcutPath) {
    Remove-Item -LiteralPath $ShortcutPath -Force
}
if (Test-Path -LiteralPath $ResolvedDirectory) {
    Remove-Item -LiteralPath $ResolvedDirectory -Recurse -Force
}
Write-Host "Backgammon application files removed. User saves and logs remain in %LOCALAPPDATA%\Backgammon."
