#!/usr/bin/env python3
"""Build only the current OS, collecting explicit application files, never user data."""
import argparse
import hashlib
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desktop_gui.version import VERSION


def normalize_archive_entry(entry):
    entry.uid = entry.gid = 0
    entry.uname = entry.gname = ''
    entry.mtime = 0
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', default=VERSION)
    parser.add_argument('--local-only', action='store_true', help='Allow uncommitted changes for local verification; cannot upload')
    args = parser.parse_args()
    from desktop_gui.updates import version_key
    version_key(args.version)
    system = platform.system().lower()
    arch = platform.machine().lower()
    if arch not in ('x86_64', 'amd64') or system not in ('linux', 'windows'):
        parser.error('Current installer templates support Linux/Windows x86_64 only.')
    if args.version != VERSION:
        parser.error('Set desktop_gui/version.py using release.py prepare before building.')
    dirty = subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True)
    if dirty.strip() and not args.local_only:
        parser.error('Commit tracked source changes before creating release binaries.')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    (ROOT / 'build').mkdir(exist_ok=True)
    (ROOT / 'build/source-commit').unlink(missing_ok=True)
    command = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
               '--onedir', '--python-option', 'u', '--name', 'MapsExplorer', '--distpath', str(ROOT / 'dist'),
               '--workpath', str(ROOT / 'build'), '--specpath', str(ROOT / 'build'),
               '--collect-all', 'curl_cffi', '--hidden-import', 'desktop_gui.runner',
               '--add-data', f'{ROOT / "desktop_gui/icons"}:desktop_gui/icons']
    # Preserve third-party license metadata alongside the replaceable shared libraries.
    for package in ('PySide6_Essentials', 'shiboken6', 'curl_cffi', 'requests', 'cryptography',
                    'certifi', 'cffi', 'charset_normalizer', 'idna', 'urllib3', 'pycparser'):
        command += ['--copy-metadata', package]
    command += ['--exclude-module', 'PySide6.QtWebEngineCore',
                '--exclude-module', 'PySide6.QtWebEngineWidgets']
    if system == 'windows':
        command += ['--hide-console', 'hide-early']
    # Keep console stdin for cooperative scraper stop in the frozen child.
    command.append(str(ROOT / 'gui.py'))
    subprocess.run(command, cwd=ROOT, check=True)
    bundle = ROOT / 'dist/MapsExplorer'
    for name in ('LICENSE', 'ATTRIBUTION.md', 'THIRD_PARTY_NOTICES.md'):
        shutil.copy2(ROOT / name, bundle / name)
    shutil.copytree(ROOT / 'packaging/licenses', bundle / 'licenses', dirs_exist_ok=True)
    python_license = Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt'
    if not python_license.exists():
        python_license = Path(sys.base_prefix) / 'LICENSE.txt'
    if not python_license.exists():
        raise RuntimeError('Python license missing; supply a Python installation including LICENSE.txt')
    shutil.copy2(python_license, bundle / 'PYTHON-LICENSE.txt')
    # Freeze a fictional smoke test before any upload is allowed.
    import os
    with tempfile.TemporaryDirectory(prefix='maps-bundle-smoke-') as temporary:
        smoke_env = {**os.environ, 'QT_QPA_PLATFORM': 'offscreen',
                     'XDG_CONFIG_HOME': temporary, 'XDG_DATA_HOME': temporary,
                     'LOCALAPPDATA': temporary}
        executable = str(bundle / ('MapsExplorer.exe' if system == 'windows' else 'MapsExplorer'))
        subprocess.run([executable, '--demo', '--smoke-test'], env=smoke_env, check=True, timeout=90)
        subprocess.run([executable, '--run-scraper', '--help'], env=smoke_env, check=True, timeout=30)
    destination = ROOT / 'dist/installers'
    destination.mkdir(parents=True, exist_ok=True)
    if system == 'windows':
        compiler = shutil.which('ISCC') or str(Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)')) / 'Inno Setup 6/ISCC.exe')
        subprocess.run([compiler, f'/DAppVersion={VERSION}', f'/DNumericVersion={VERSION.split("-")[0]}', str(ROOT / 'packaging/windows.iss')], check=True)
        installer = destination / f'MapsExplorer-{VERSION}-windows-x86_64-setup.exe'
    else:
        payload = ROOT / 'build/payload.tar.gz'
        with tarfile.open(payload, 'w:gz') as archive:
            archive.add(bundle, arcname='MapsExplorer', filter=normalize_archive_entry)
        installer = destination / f'MapsExplorer-{VERSION}-linux-x86_64-setup.run'
        with installer.open('wb') as output:
            output.write((ROOT / 'packaging/linux-install.sh').read_bytes())
            with payload.open('rb') as source:
                shutil.copyfileobj(source, output)
        installer.chmod(0o755)
    with installer.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    installer.with_name(installer.name + '.sha256').write_text(f'{digest}  {installer.name}\n')
    record = ROOT / 'build/source-commit'
    record.unlink(missing_ok=True)
    if not args.local_only:
        record.write_text(commit + '\n')
    print(installer.name)


if __name__ == '__main__':
    main()
