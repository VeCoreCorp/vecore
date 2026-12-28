#!/usr/bin/env bash
# VECORE user-space installer: ~/.local, без sudo.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/vecore"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

mkdir -p "$DATA" "$BIN" "$APPS"
echo "→ Копирую VECORE в $DATA"
cp -a "$ROOT/vecore.py" "$ROOT/core" "$ROOT/tweaks" "$ROOT/ui" "$ROOT/rules" "$ROOT/catalog" "$ROOT/assets" "$ROOT/packs" "$ROOT/packaging" "$DATA/"

cat > "$BIN/vecore" <<EOF
#!/usr/bin/env bash
exec python3 "$DATA/vecore.py" "\$@"
EOF
chmod +x "$BIN/vecore"

sed "s|^Exec=.*|Exec=$BIN/vecore|; s|^Icon=.*|Icon=$DATA/assets/vecore.svg|" \
    "$ROOT/packaging/local.vecore.desktop" > "$APPS/local.vecore.desktop"

echo "✓ Готово:"
echo "  GUI:           vecore"
echo "  Демо-режим:    vecore --demo"
echo "  Пресет:        vecore preset games"
echo "  Аудит:         vecore audit"
echo "  Откат:         vecore revert --all"
echo "  .desktop:      $APPS/local.vecore.desktop"
