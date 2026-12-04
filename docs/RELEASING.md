# Desktop installers and draft releases

The desktop version starts at **0.0.1-dev.1**. It is separate from the original
scraper's unchanged Python package version. Releases run locally; no GitHub Actions.

## Install and run

Download the installer matching your OS from the repository's **Releases** page.
Windows: run `MapsExplorer-<version>-windows-x86_64-setup.exe`; it installs for your
user and creates shortcuts. Linux: run
`sh MapsExplorer-<version>-linux-x86_64-setup.run`, then open Maps Explorer from the
applications menu (or `~/.local/bin/maps-explorer`). No Python, pip, virtual
environment, API key, browser driver or administrator account is needed to install.
Extraction needs internet; viewing saved data works offline. The optional local
MCP server integration uses the separate source installation in this first
development build; its optional SDK is not included in the desktop installer. Both installers bundle
Python, Qt and runtime dependencies, with license notices and replaceable libraries.

Supports x86_64 Windows and Linux desktop systems. Linux still needs system desktop
libraries, including Qt's X11/Wayland dependencies. Build on the oldest supported
Linux distribution: a binary built on a newer glibc cannot run on older glibc.
The first development binary is built on rolling Linux with glibc 2.44; compatibility with
older distributions is not established. Windows executables are currently unsigned;
Windows may show its normal publisher/reputation prompt. Windows execution requires
separate testing before publication.

Packaged data is stored under `%LOCALAPPDATA%\MapsExplorer` on Windows and
`${XDG_DATA_HOME:-~/.local/share}/MapsExplorer` on Linux. Installation upgrades keep
this data; source launches retain their existing project database behavior.
Linux retains the previous program directory as `app.previous`. Uninstall Linux by
removing `MapsExplorer/app`, `app.previous`, `~/.local/bin/maps-explorer` and the
`maps-explorer.desktop` entry under the application-data `applications` directory.
Windows uses Settings → Apps. Neither uninstaller deletes your saved databases.

## Automatic updates

Packaged builds check GitHub in the background at startup and automatically download
newer compatible published installers. **Settings → Application updates** defaults
to **Stable releases only** even when running a development build. Opt into
**Development releases (may be buggy)** to receive development builds as well as
stable builds. Version comparison is numeric; a stable version supersedes development
builds of the same version. Drafts and releases missing this platform's installer or
checksum are ignored. Channel changes discard pending updates from the previous
channel. Turn off automatic checks or check manually in the same settings group.

The app validates SHA-256 before offering a restart. Approve the prompt or use
**Install downloaded update and close** when your work is idle, then reopen the app
after installation. Active extraction, loading and provider/AI requests block
installation. Automatic updates do not run scraping, refresh saved records, or send
business data. Checks contact GitHub with the normal network metadata of a request;
no GitHub token is needed. Checksums detect damaged downloads; they are not an
independent publisher signature. Source checkouts use Git to update instead.

## Maintainer prerequisites (one time per build machine)

Use Python 3.11+ in a virtual environment, Git, and authenticated GitHub CLI (`gh auth
login`). Install build dependencies with `python -m pip install -r requirements-build.txt`.
On Windows also install Inno Setup 6 and put `ISCC.exe` on PATH (the default install
location is detected). These requirements apply to build machines, not app users.
Build Windows on Windows and Linux on Linux; PyInstaller does not cross-compile a
Windows app from Linux. A Windows VM is suitable. Use matching source commits on
both systems. Build artifacts live in ignored `build/` and `dist/` directories.

## First development draft

```sh
python scripts/release.py prepare --new --version 0.0.1-dev.1
# Review, commit and push your source with an explicit file list first.
python scripts/release.py build
python scripts/release.py draft
```

The last command uploads only the current platform installer and its SHA-256
sidecar to an **unpublished draft**, marked as a prerelease for `-dev.N` versions.
It never publishes a release, uploads JSON exports or uses wildcard uploads. The
build first runs the bundled app's fictional offscreen startup test. To inspect an
uncommitted local build without permitting uploads, run
`python scripts/build_desktop.py --local-only`.

On the second OS, check out the **exact commit** used by the draft, then:

```sh
python scripts/release.py prepare --existing v0.0.1-dev.1
python scripts/release.py build
python scripts/release.py draft
```

Both platforms use the same draft and tag. Uploads require a clean committed build,
a source commit already on GitHub, and the same draft target commit. Existing assets
are never overwritten: remove an incorrect asset manually from the draft before
retrying. A partial upload may require removing the uploaded installer before retry.
After testing both installers, publish the draft yourself in GitHub's release UI.
Never create a new version just to add the other OS to a draft.

## Next version

```sh
python scripts/release.py prepare --new --channel development
# Review/commit/push, then build and draft as above.
```

Automatic versioning considers remote release tags (including drafts) and repository
tags. Development defaults increment `dev.N`; after a stable release they start the
next patch's `dev.1`. `--channel stable` promotes the current development version to
stable. `--bump minor` or `--bump major` starts a larger version. An explicit
`--version X.Y.Z[-dev.N]` is also supported. Preparation changes only
`desktop_gui/version.py`; it does not commit, push or publish.

References: [PyInstaller platforms](https://pyinstaller.org/en/latest/),
[GitHub release API](https://docs.github.com/en/rest/releases/releases),
[Inno Setup](https://jrsoftware.org/isinfo.php).
