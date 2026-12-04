#!/usr/bin/env python3
"""Prepare desktop versions, build locally, and upload only to GitHub drafts."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desktop_gui.updates import asset_name, version_key
from desktop_gui.version import REPOSITORY, VERSION


def gh(*args):
    return subprocess.check_output(['gh', *args], cwd=ROOT, text=True)


def releases():
    return [release for page in json.loads(gh('api', '--paginate', '--slurp', f'repos/{REPOSITORY}/releases?per_page=100')) for release in page]


def next_version(tags, channel, bump):
    keys = []
    for tag in tags:
        try:
            keys.append((version_key(tag), tag.removeprefix('v')))
        except ValueError:
            pass
    if not keys:
        return '0.0.1-dev.1' if channel == 'development' else '0.0.1'
    key, _ = max(keys)
    major, minor, patch, stable, dev = key
    if channel == 'development' and not stable and bump == 'patch':
        return f'{major}.{minor}.{patch}-dev.{dev + 1}'
    if channel == 'stable' and not stable and bump == 'patch':
        return f'{major}.{minor}.{patch}'
    if bump == 'major':
        major, minor, patch = major + 1, 0, 0
    elif bump == 'minor':
        minor, patch = minor + 1, 0
    else:
        patch += 1
    return f'{major}.{minor}.{patch}' + ('-dev.1' if channel == 'development' else '')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    prepare = sub.add_parser('prepare', help='Choose a new version or reuse an existing draft before building')
    mode = prepare.add_mutually_exclusive_group(required=True)
    mode.add_argument('--new', action='store_true')
    mode.add_argument('--existing', metavar='TAG')
    prepare.add_argument('--version', help='Explicit new version, e.g. 0.0.1-dev.1')
    prepare.add_argument('--channel', choices=['stable', 'development'], default='development')
    prepare.add_argument('--bump', choices=['patch', 'minor', 'major'], default='patch')
    sub.add_parser('build', help='Build and smoke-test this operating system')
    sub.add_parser('draft', help='Create or reuse this version draft and upload this OS installer')
    args = parser.parse_args()
    if args.action == 'build':
        subprocess.run([sys.executable, str(ROOT / 'scripts/build_desktop.py')], check=True)
        return
    found = releases()
    if args.action == 'prepare':
        if args.existing:
            release = next((r for r in found if r['tag_name'] == args.existing), None)
            if not release or not release['draft']:
                parser.error('Existing tag must identify an unpublished draft.')
            version = release['tag_name'].removeprefix('v')
        else:
            tags = json.loads(gh('api', '--paginate', '--slurp', f'repos/{REPOSITORY}/tags?per_page=100'))
            all_tags = [r['tag_name'] for r in found] + [t['name'] for page in tags for t in page]
            version = args.version or next_version(all_tags, args.channel, args.bump)
            if 'v' + version in all_tags or version in all_tags:
                parser.error('Version already exists; choose --existing to reuse its draft.')
        version_key(version)
        (ROOT / 'desktop_gui/version.py').write_text(f'"""Desktop release version; independent of the preserved upstream CLI version."""\nVERSION = {version!r}\nREPOSITORY = {REPOSITORY!r}\n')
        print(f'Prepared {version}. Commit and push source, then run build and draft on each OS.')
        return
    tag = 'v' + VERSION
    release = next((r for r in found if r['tag_name'] == tag), None)
    if release and not release['draft']:
        parser.error('Refusing to modify a published release.')
    name = asset_name(VERSION)
    installer = ROOT / 'dist/installers' / name
    checksum = installer.with_name(name + '.sha256')
    if not installer.is_file() or not checksum.is_file():
        parser.error('Build this OS installer first.')
    with installer.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if checksum.read_text().strip() != f'{digest}  {name}':
        parser.error('Installer checksum mismatch. Rebuild before uploading.')
    head = gh('api', f'repos/{REPOSITORY}/commits/' + subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip())
    commit = json.loads(head)['sha']
    if release and release['target_commitish'] != commit:
        parser.error('Draft targets different source. Check out its exact commit before building.')
    # Build records bind assets to reviewed, committed source.
    record = ROOT / 'build/source-commit'
    if not record.exists() or record.read_text().strip() != commit:
        parser.error('Build was not made from the current clean committed source; rebuild.')
    if not release:
        body = {'tag_name': tag, 'name': f'Maps Explorer {VERSION}', 'draft': True,
                'prerelease': '-dev.' in VERSION, 'target_commitish': commit,
                'body': 'Desktop installers with bundled Python and dependencies. Development builds may be buggy.\n\nMaintainer: test both operating systems and publish this draft manually. Original scraper by Sonagara Vasram (MIT).'}
        release = json.loads(subprocess.check_output(['gh', 'api', f'repos/{REPOSITORY}/releases', '--method', 'POST', '--input', '-'], input=json.dumps(body), cwd=ROOT, text=True))
    # No arbitrary glob upload, no overwrite of existing assets, no publish operation.
    existing = {a['name'] for a in release['assets']}
    for path in (installer, checksum):
        if path.name in existing:
            parser.error('Asset already exists; remove it manually from the draft before retrying.')
    subprocess.run(['gh', 'release', 'upload', tag, str(installer), str(checksum), '--repo', REPOSITORY], check=True)
    print('Draft only: ' + release['html_url'])


if __name__ == '__main__':
    main()
