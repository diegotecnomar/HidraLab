#!/usr/bin/env python3
"""Construye un paquete portable para el sistema en el que se ejecuta."""
import os
import platform
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'


def main():
    system = platform.system()
    if system not in ('Windows', 'Linux'):
        raise SystemExit('Ejecuta este script en Windows o Linux.')
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                    '--onedir', '--windowed', '--name', 'HidraLab',
                    '--add-data', f'{ROOT / "recursos"}{os.pathsep}recursos',
                    '--distpath', str(DIST), '--workpath', str(ROOT / 'build' / 'pyinstaller'),
                    '--specpath', str(ROOT / 'build'), str(ROOT / 'hidralab.py')],
                   cwd=ROOT, check=True)
    folder = DIST / 'HidraLab'
    shutil.copy2(ROOT / 'README.md', folder / 'LEEME.md')
    filename = DIST / f'HidraLab-{system}-{platform.machine()}.zip'
    # Preserve executable permissions when a Linux archive is unpacked by unzip.
    with zipfile.ZipFile(filename, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob('*')):
            if path.is_file(): archive.write(path, Path('HidraLab') / path.relative_to(folder))
    print(f'Paquete portable creado: {filename}')


if __name__ == '__main__':
    main()
