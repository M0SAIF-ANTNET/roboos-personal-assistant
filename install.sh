#!/usr/bin/env bash
# Install Slate Assistant user-level: scripts to ~/.local/bin, units to ~/.config/systemd/user.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bin="${HOME}/.local/bin"
units="${HOME}/.config/systemd/user"

mkdir -p "$bin" "$units" "${HOME}/.config/jarvis" "${HOME}/.local/share/jarvis"

install -m 755 "$here"/bin/* "$bin"/
install -m 644 "$here"/systemd/*.service "$here"/systemd/*.timer "$units"/ 2>/dev/null || true
systemctl --user daemon-reload

echo "Installed to $bin"
echo "Next: cp config/jarvis.env.example ~/.config/jarvis/jarvis.env and edit it."
