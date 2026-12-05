import os
import sys

from PyInstaller.utils.hooks import collect_submodules

ROOT = os.path.abspath(SPECPATH)
if os.name == "nt":
    native_name = "libcubiomes.dll"
elif sys.platform == "darwin":
    native_name = "libcubiomes.dylib"
else:
    native_name = "libcubiomes.so"
native_library = os.path.join(ROOT, "lib", native_name)

a = Analysis(
    [os.path.join(ROOT, "src", "main.py")],
    pathex=[ROOT],
    binaries=[(native_library, ".")],
    datas=[
        (os.path.join(ROOT, "LICENSE"), "."),
        (os.path.join(ROOT, "assets", "terrain_viewer.html"), "assets"),
        (os.path.join(ROOT, "assets", "bedrockseed3d.svg"), "assets"),
        (os.path.join(ROOT, "THIRD_PARTY_NOTICES.md"), "."),
    ],
    hiddenimports=collect_submodules("PySide6.QtWebEngineCore")
    + collect_submodules("PySide6.QtWebEngineWidgets")
    + collect_submodules("PySide6.QtSvg"),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="BedrockSeed3D",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
)
