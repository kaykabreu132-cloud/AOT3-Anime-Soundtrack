# A.O.T. 3 Anime Soundtrack — R30 source for Nexus Mods review

Steam build 26917873, Windows x64. This repository contains source and build instructions only. Game data, recorded music, binary patches and compiled software are excluded.

## Standalone release

- Instalar.py provides the Tk interface, single-instance check and local test mode.
- install.py discovers Steam libraries, checks the build and game process, verifies SHA-256 values, applies local patches, stages files, backs up originals and restores them on request. It uses tasklist.exe to check for AOT3.exe.
- revisao.json lists the eight targets, sizes and hashes for original, patched and patch files.
- Instalar.spec uses relative paths in place of the original build machine paths.

Build from this directory on Windows with CPython 3.14.7 x64 and PyInstaller 6.22.3.

    python -m pip install pyinstaller==6.22.3
    python -m PyInstaller --clean --noconfirm Instalar.spec
    dist\Instalar\Instalar.exe --ui-test

The application runs offline. A complete install test requires the original release's Musicas folder next to Instalar.exe and compatible game files. The GUI test only opens and closes the interface. The build does not promise a byte-identical executable across machines.

Local verification compared both compiled Python code objects against the embedded modules in the packaged EXE and compared revisao.json byte for byte with the archived copy. Both comparisons passed.

Original local Windows ZIP SHA-256
    4b7477fcfceceeeed88ffad46d681f554aaa89d8f4bd026dbfd88e12440c2de0
Instalar.exe SHA-256
    a6126182b80ed45bfc739b9ce4c8b1ee18e6c60777208a147b9d39c57e0b29b4

## Mod Loader edition

The separate R30 file mod contains eight data files only. The third-party A.O.T. 3 Mod Loader is a separate dependency. The packaging script is included for inspection with machine-specific paths replaced by a command-line argument and the local manifest. It runs on the packaging machine only. It expects an existing patched R30 installation and checks each output against the manifest. The archive includes game banks and soundtrack audio. Redistribution permissions are a separate review issue.

    python build_loader.py "PATH_TO_PATCHED_GAME"

Local Mod Loader ZIP SHA-256
    e64af9cd7ce6ec561586c4082cbf3ae67f022968bd534f3221a55656fa610486

AI was used extensively to write the installer and packaging code.
