#!/bin/sh
# Self-extracting per-user installer. No root, Python or pip required.
set -eu
install_root="${XDG_DATA_HOME:-$HOME/.local/share}/MapsExplorer/app"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
line=$(awk '/^__MAPS_PAYLOAD__$/{print NR + 1; exit}' "$0")
tail -n +"$line" "$0" | tar -xz -C "$work"
mkdir -p "$(dirname "$install_root")"
rm -rf "${install_root}.previous"
if [ -d "$install_root" ]; then mv "$install_root" "${install_root}.previous"; fi
mv "$work/MapsExplorer" "$install_root"
mkdir -p "$HOME/.local/bin" "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ln -sfn "$install_root/MapsExplorer" "$HOME/.local/bin/maps-explorer"
cat > "${XDG_DATA_HOME:-$HOME/.local/share}/applications/maps-explorer.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Maps Explorer
Exec="$install_root/MapsExplorer"
Terminal=false
Categories=Utility;
DESKTOP
printf '%s\n' 'Installed Maps Explorer. Open it from your applications menu.'
exit 0
__MAPS_PAYLOAD__
