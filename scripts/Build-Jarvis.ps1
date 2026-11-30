$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $acoustic = python -c "from pathlib import Path; from pocketsphinx import get_model_path; print(Path(get_model_path()) / 'en-us' / 'en-us')"
    if ($LASTEXITCODE -ne 0) { throw 'No se encontró el modelo acústico.' }
    $portaudio = python -c "import _sounddevice_data; from pathlib import Path; print(Path(next(iter(_sounddevice_data.__path__))) / 'portaudio-binaries')"
    if ($LASTEXITCODE -ne 0) { throw 'No se encontró PortAudio.' }
    python tools/windows_version.py version-info.txt
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar la información de versión.' }
    $options = @(
      '--noconfirm', '--clean', '--paths', 'src', '--onefile', '--windowed', '--name', 'JARVIS', '--icon', 'assets/tray/waiting.ico', '--version-file', 'version-info.txt',
      '--collect-binaries', 'vosk',
      '--copy-metadata', 'pocketsphinx', '--copy-metadata', 'sounddevice', '--copy-metadata', 'numpy',
      '--add-binary', "${portaudio}/libportaudio64bit.dll:_sounddevice_data/portaudio-binaries",
      '--add-binary', "${portaudio}/libportaudio64bit-asio.dll:_sounddevice_data/portaudio-binaries",
      '--add-data', "${acoustic}:pocketsphinx/model/en-us/en-us",
      '--add-data', 'assets:assets'
    )
    python -m PyInstaller @options jarvis_gui.py
    if ($LASTEXITCODE -ne 0) { throw 'Falló el empaquetado.' }
    $version = python -c 'from jarvis.updates.updater import VERSION; print(VERSION)'
    if ((Get-Item dist/JARVIS.exe).VersionInfo.ProductVersion -ne $version) { throw 'Versión incorrecta en el ejecutable.' }
    $limit = python -c "from jarvis.updates.updater import MAX_SIZE; print(MAX_SIZE)"
    if ((Get-Item dist/JARVIS.exe).Length -gt [long]$limit) { throw 'El ejecutable supera el límite del actualizador.' }
} finally {
    Pop-Location
}
