# -*- mode: python ; coding: utf-8 -*-
import sys

IS_WIN = sys.platform == 'win32'
IS_MAC = sys.platform == 'darwin'

hiddenimports = [
    'handright_native',
    'uvicorn.logging',
    'uvicorn.loops',
    'uvicorn.loops.auto',
    'uvicorn.protocols',
    'uvicorn.protocols.http',
    'uvicorn.protocols.http.auto',
    'uvicorn.protocols.websockets',
    'uvicorn.protocols.websockets.auto',
    'uvicorn.lifespan',
    'uvicorn.lifespan.on',
]

if IS_WIN:
    hiddenimports.extend([
        'webview.platforms.edgechromium',
        'clr_loader',
        'pythonnet',
    ])

a = Analysis(
    ['run_desktop.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets'), ('src/frontend/dist', 'src/frontend/dist')],
    hiddenimports=hiddenimports,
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
    [],
    exclude_binaries=True,
    name='Handright Studio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Handright Studio',
)
if IS_MAC:
    app = BUNDLE(
        coll,
        name='Handright Studio.app',
        icon=None,
        bundle_identifier='com.attatani.handright-studio',
    )
