param(
    [switch]$SkipBuildToolInstall
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "Project virtual environment not found. Create it with: python -m venv .venv"
}

Push-Location $ProjectRoot
try {
    $version = & $Python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
    if ($LASTEXITCODE -ne 0 -or $version -ne "3.15") {
        throw "The release build requires the project Python 3.15 environment; found $version."
    }

    if (-not $SkipBuildToolInstall) {
        & $Python -m pip install -r requirements-build.txt
        if ($LASTEXITCODE -ne 0) { throw "Could not install pinned build tools." }
    }

    & $Python -m pip check
    if ($LASTEXITCODE -ne 0) { throw "Dependency consistency check failed." }

    & $Python -m PyInstaller --clean --noconfirm Backgammon.spec
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

    $Executable = Join-Path $ProjectRoot "dist\Backgammon\Backgammon.exe"
    if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
        throw "Build completed without the expected executable: $Executable"
    }

    $CheckProcess = Start-Process -FilePath $Executable -ArgumentList "--self-check" -WindowStyle Hidden -Wait -PassThru
    if ($CheckProcess.ExitCode -ne 0) {
        throw "Packaged executable self-check failed with exit code $($CheckProcess.ExitCode)."
    }

    $StageRoot = Join-Path $ProjectRoot "build\release-package"
    $BuildRoot = [System.IO.Path]::GetFullPath((Join-Path $ProjectRoot "build")).TrimEnd("\") + "\"
    $ResolvedStage = [System.IO.Path]::GetFullPath($StageRoot)
    if (-not $ResolvedStage.StartsWith($BuildRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Release staging directory escaped the build workspace."
    }
    if (Test-Path -LiteralPath $ResolvedStage) {
        Remove-Item -LiteralPath $ResolvedStage -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $ResolvedStage | Out-Null
    Copy-Item -LiteralPath (Join-Path $ProjectRoot "dist\Backgammon") `
        -Destination (Join-Path $ResolvedStage "Backgammon") -Recurse
    Copy-Item -LiteralPath (Join-Path $ProjectRoot "installer\Install-Backgammon.ps1") -Destination $ResolvedStage
    Copy-Item -LiteralPath (Join-Path $ProjectRoot "installer\Uninstall-Backgammon.ps1") -Destination $ResolvedStage
    $Archive = Join-Path $ProjectRoot "dist\Backgammon-Windows-x64.zip"
    Compress-Archive -Path (Join-Path $ResolvedStage "*") -DestinationPath $Archive -Force
    Remove-Item -LiteralPath $ResolvedStage -Recurse -Force

    Write-Host "Build and offline self-check passed: $Executable"
    Write-Host "Portable installer package: $Archive"
}
finally {
    Pop-Location
}
