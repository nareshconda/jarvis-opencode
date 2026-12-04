#!/usr/bin/env bash
# Installs jnc to ~/.local/bin (or $PREFIX/bin). Part of Jarvis OpenCode by Naresh Conda (MIT).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${PREFIX:-$HOME/.local}/bin"
mkdir -p "$dest"
install -m 755 "$here/jnc" "$dest/jnc"
echo "Installed $dest/jnc"
case ":$PATH:" in
  *":$dest:"*) ;;
  *) echo "Add it to your PATH:  echo 'export PATH=\"$dest:\$PATH\"' >> ~/.bashrc && source ~/.bashrc" ;;
esac
command -v opencode >/dev/null 2>&1 || [ -x "$HOME/.opencode/bin/opencode" ] || \
  echo "OpenCode isn't installed yet:  curl -fsSL https://opencode.ai/v2/install | bash"
echo "Next: run  jnc --check  (it creates ~/.config/jnc/config.env for you to fill in)"
