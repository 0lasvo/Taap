# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['desktop.py'],
    pathex=[],
    binaries=[],
    datas=[('templates', 'templates'), ('static', 'static'), ('vocab_base.json', '.'), ('vocab_extra.json', '.'), ('ejemplos.json', '.'), ('ipa.json', '.'), ('lecturas.json', '.'), ('LICENCIA_CMUDICT.txt', '.'), ('google_client.json', '.')],
    hiddenimports=['openpyxl', 'fsrs'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['numpy', 'pandas', 'PIL', 'spacy', 'nltk', 'language_tool_python', 'anthropic', 'pytest', 'matplotlib', 'lxml', 'jedi', 'IPython', 'tornado'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Taap',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['static/app.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Taap',
)
