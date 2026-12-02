#!/bin/bash
# Launch all 6 agents detached through your Cotal manager, then kick off a round.
# Run this in a normal Terminal (not from inside an agent's shell):
#   bash ./start_all.sh            # 3-problem test round
#   bash ./start_all.sh 5          # 5-problem round
#   bash ./start_all.sh 5 import   # use writer/problems.md instead of writing new ones
# Watch an agent:   cotal attach <name> --space "$COTAL_SPACE_NAME"     (Ctrl-] or close the tab to detach)
# Stop everything:  bash ./stop_all.sh
set -u
SPACE="${COTAL_SPACE_NAME:?Set COTAL_SPACE_NAME to your Cotal space name (see cotal status)}"
COTAL="$(command -v cotal || true)"
[ -z "$COTAL" ] && [ -x /Applications/Cotal.app/Contents/Resources/bin/cotal ] && COTAL=/Applications/Cotal.app/Contents/Resources/bin/cotal
[ -z "$COTAL" ] && [ -x "$HOME/.cotal/bin/cotal" ] && COTAL="$HOME/.cotal/bin/cotal"
[ -z "$COTAL" ] && { echo "✗ cotal CLI not found (looked on PATH and in /Applications/Cotal.app)"; exit 1; }
COUNT="${1:-3}"
MODE="${2:-write}"
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "→ stopping any demo agents left from a previous run"
for n in writer mutator solver_a solver_b verifier reviewer; do
  "$COTAL" stop "$n" --space "$SPACE" >/dev/null 2>&1 || true
done
sleep 3  # let stopped seats leave the roster before reusing their names

python3 -I "$ROOT/tools/board.py" reset >/dev/null
rm -f "$ROOT/mutator/secret.jsonl"
open "$ROOT/board/index.html" 2>/dev/null || true

launch() {  # name, kickoff prompt
  local name="$1" prompt="$2" dir="$ROOT/$1"
  echo "→ launching $name"
  "$COTAL" spawn -d --space "$SPACE" --file "$dir/persona.md" --cwd "$dir" --name "$name" --prompt "$prompt" \
    || { echo "✗ $name failed to launch. Fix that error, then run stop_all.sh before retrying."; exit 1; }
}

# Listeners first, so nothing posted later is missed.
launch reviewer "Read ../PROTOCOL.md, then wait for messages on your channels."
launch solver_a "Read ../PROTOCOL.md, then wait for problems on #bmt.problems."
launch solver_b "Read ../PROTOCOL.md, then wait for problems on #bmt.problems."
launch verifier "Read ../PROTOCOL.md, then wait for problems on #bmt.problems."
launch mutator  "Read ../PROTOCOL.md, then wait for drafts on #bmt.drafts."

if [ "$MODE" = "import" ]; then
  KICK="Read ../PROTOCOL.md. Start a round in import mode: use the problems in problems.md (the first $COUNT of them)."
else
  KICK="Read ../PROTOCOL.md. Start a round: $COUNT problems, difficulty medium, each from a different topic."
fi
launch writer "$KICK"

echo
echo "All 6 agents are up. The board is open: $ROOT/board/index.html"
echo "When every problem is APPROVED/REJECTED:"
echo "  python3 $ROOT/tools/board.py reveal --secret mutator/secret.jsonl"
echo "  python3 $ROOT/tools/make_overleaf.py   # then upload reviewer/approved/overleaf-upload.zip to Overleaf"
