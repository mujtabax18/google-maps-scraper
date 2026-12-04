"""Public GitHub release selection and verified installer downloads (no Qt)."""
import hashlib
import json
from pathlib import Path
import platform
import re
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from .version import REPOSITORY


def version_key(value):
    match = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)(?:-dev\.(\d+))?', value)
    if not match:
        raise ValueError('Expected X.Y.Z or X.Y.Z-dev.N')
    major, minor, patch, dev = match.groups()
    return (int(major), int(minor), int(patch), 1 if dev is None else 0, int(dev or 0))


def asset_name(version, system=None, machine=None):
    system = system or platform.system().lower()
    machine = (machine or platform.machine()).lower()
    if machine not in ('amd64', 'x86_64') or system not in ('linux', 'windows'):
        raise ValueError('Updates support Linux/Windows x86_64 installers.')
    suffix = 'exe' if system == 'windows' else 'run'
    return f'MapsExplorer-{version.removeprefix("v")}-{system}-x86_64-setup.{suffix}'


def select_release(releases, current, channel='stable'):
    candidates = []
    for release in releases:
        try:
            key = version_key(release['tag_name'])
            name = asset_name(release['tag_name'])
        except (KeyError, ValueError):
            continue
        if release.get('draft') or key <= version_key(current):
            continue
        if channel != 'development' and (release.get('prerelease') or key[3] == 0):
            continue
        names = {a['name'] for a in release.get('assets', []) if a.get('state') == 'uploaded'}
        if {name, name + '.sha256'} <= names:
            candidates.append((key, release))
    return max(candidates, key=lambda pair: pair[0])[1] if candidates else None


def read_url(url, *, limit=8 * 1024 * 1024):
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname not in ('api.github.com', 'github.com'):
        raise ValueError('Update URL must use GitHub HTTPS.')
    if parsed.hostname == 'github.com' and not parsed.path.startswith('/' + REPOSITORY + '/releases/download/'):
        raise ValueError('Unexpected release asset repository.')
    request = Request(url, headers={'User-Agent': 'MapsExplorer-Updater', 'Accept': 'application/vnd.github+json' if parsed.hostname == 'api.github.com' else 'application/octet-stream'})
    with urlopen(request, timeout=35) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Update response exceeds size limit.')
    return data


def find_update(current, channel):
    releases = []
    for page in range(1, 11):
        batch = json.loads(read_url(f'https://api.github.com/repos/{REPOSITORY}/releases?per_page=100&page={page}'))
        if not isinstance(batch, list):
            raise ValueError('Unexpected GitHub release response.')
        releases.extend(batch)
        if len(batch) < 100:
            break
    return select_release(releases, current, channel)


def download_update(release, directory):
    name = asset_name(release['tag_name'])
    assets = {a['name']: a for a in release['assets']}
    checksum = read_url(assets[name + '.sha256']['browser_download_url'], limit=1024).decode().split()
    if len(checksum) != 2 or checksum[1] != name or not re.fullmatch('[0-9a-fA-F]{64}', checksum[0]):
        raise ValueError('Invalid release checksum.')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / name
    temporary = target.with_suffix(target.suffix + '.part')
    # Stream large bundles instead of retaining the installer in memory.
    url = assets[name]['browser_download_url']
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname != 'github.com' or not parsed.path.startswith('/' + REPOSITORY + '/releases/download/'):
        raise ValueError('Unexpected installer URL.')
    digest = hashlib.sha256()
    try:
        with urlopen(Request(url, headers={'User-Agent': 'MapsExplorer-Updater'}), timeout=35) as response, temporary.open('wb') as output:
            total = 0
            while block := response.read(1024 * 1024):
                total += len(block)
                if total > 1024 * 1024 * 1024:
                    raise ValueError('Installer exceeds size limit.')
                digest.update(block)
                output.write(block)
        if digest.hexdigest() != checksum[0].lower():
            raise ValueError('Installer checksum mismatch; update rejected.')
        temporary.replace(target)
        target.chmod(0o700)
        return target
    finally:
        temporary.unlink(missing_ok=True)
