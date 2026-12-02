#!/bin/bash
# Stop all 6 demo agents. Leaves the board, logs and slides in place.
SPACE="${COTAL_SPACE_NAME:?Set COTAL_SPACE_NAME to your Cotal space name (see cotal status)}"
COTAL="$(command -v cotal || true)"
[ -z "$COTAL" ] && [ -x /Applications/Cotal.app/Contents/Resources/bin/cotal ] && COTAL=/Applications/Cotal.app/Contents/Resources/bin/cotal
[ -z "$COTAL" ] && [ -x "$HOME/.cotal/bin/cotal" ] && COTAL="$HOME/.cotal/bin/cotal"
[ -z "$COTAL" ] && { echo "✗ cotal CLI not found (looked on PATH and in /Applications/Cotal.app)"; exit 1; }
for n in writer mutator solver_a solver_b verifier reviewer; do
  echo "→ stopping $n"; "$COTAL" stop "$n" --space "$SPACE" 2>&1 | tail -1
done
