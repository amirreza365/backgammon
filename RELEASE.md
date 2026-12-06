# Windows release build

The release artifact is a 64-bit Windows onedir application built with Python 3.15 and PyInstaller 6.22.3. It includes the NumPy model checkpoint and license notices. The target computer does not need Python or an internet connection.

## Build

From PowerShell at the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pip install -r requirements-build.txt
.\scripts\build_windows.ps1 -SkipBuildToolInstall
```

Or let the build script install the pinned build tools by omitting `-SkipBuildToolInstall`. It checks the interpreter version, verifies installed dependencies, builds the onedir package, and runs the packaged executable's offline self-check.

The portable installer package is `dist\Backgammon-Windows-x64.zip`. Extract it, then run `Install-Backgammon.ps1` from PowerShell. It installs per-user under `%LOCALAPPDATA%\Programs\Backgammon` and creates a Start Menu shortcut. Use `Uninstall-Backgammon.ps1` to remove the application files later. The raw distributable folder is `dist\Backgammon\`; copy the entire folder, not only `Backgammon.exe`, because `_internal` contains the Python runtime, SDL/pygame libraries, model, and notices.

## Verify and run

Run `dist\Backgammon\Backgammon.exe --self-check` to check the packaged pygame/NumPy imports and bundled neural checkpoint. Launch `Backgammon.exe` without arguments to open the game. The check and game do not access the network.

Frozen Windows builds keep logs and saved games under `%LOCALAPPDATA%\Backgammon\`, so installation under a read-only program directory remains writable for the current user. `BACKGAMMON_LOG_FILE` can override the log location.

## Validation

Release QA should run `python -m pytest -q`, `python -m pip check`, the PyInstaller build script, and the packaged self-check on the target Windows architecture. The current artifact is built for the architecture of the active Python interpreter (this workspace uses 64-bit CPython).
