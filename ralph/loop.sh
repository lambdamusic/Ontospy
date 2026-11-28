#!/usr/bin/env bash
# Ralph loop runner: runs headless Claude Code against one loop's PROMPT.md
# until the tests are green and SPEC.md has no unchecked items, or a cap is hit.
#
# Usage:  ralph/loop.sh <loop-dir> [max-iterations]
#   e.g.  ralph/loop.sh ralph/exporter
#         RALPH_MAX_ITERATIONS=3 RALPH_MODEL=haiku ralph/loop.sh ralph/exporter
#
# The loop dir holds PROMPT.md, SPEC.md, PROGRESS.md and loop.conf (see ralph/README.md).
# Works with macOS's stock bash 3.2. Needs: git, jq, claude.

set -euo pipefail

die() { echo "ralph: $*" >&2; exit 1; }

[ $# -ge 1 ] || die "usage: $0 <loop-dir> [max-iterations]"
[ -d "$1" ] || die "no such loop dir: $1"
command -v claude >/dev/null || die "claude not found on PATH"
command -v jq >/dev/null || die "jq not found on PATH"

LOOP_DIR=$(cd "$1" && pwd -P)
REPO=$(git -C "$LOOP_DIR" rev-parse --show-toplevel 2>/dev/null) || die "$LOOP_DIR is not inside a git repo"
REPO=$(cd "$REPO" && pwd -P)
LOOP=$(basename "$LOOP_DIR")
REL=${LOOP_DIR#"$REPO"/}           # loop dir relative to the repo root
for f in PROMPT.md SPEC.md PROGRESS.md loop.conf; do
  [ -f "$LOOP_DIR/$f" ] || die "missing $REL/$f"
done

# ---- config (loop.conf may override any of these) ---------------------------
TEST_CMD=""                 # required: the loop's test command, run from the repo root
MODEL=""                    # empty = Claude Code's default model
MAX_ITERATIONS=20           # hard cap per run
ITER_BUDGET_USD=""          # optional per-iteration cap, passed as --max-budget-usd
RUN_BUDGET_USD=""           # optional: stop the run once total spend reaches this
STUCK_LIMIT=3               # stop after this many iterations in a row with no new commit
ERROR_LIMIT=2               # stop after this many failed claude calls in a row
DENY_PATHS=(backlog)        # repo-relative paths the agent must never read or write
EXTRA_ALLOWED_TOOLS=()      # e.g. ("Bash(swift build*)" "Bash(ruff check*)")
COMMIT_SUMMARY=1            # commit the Runs/Spend lines at the end of the run
# shellcheck source=/dev/null
. "$LOOP_DIR/loop.conf"

[ -n "$TEST_CMD" ] || die "TEST_CMD is not set in $REL/loop.conf"
MAX_ITERATIONS=${2:-${RALPH_MAX_ITERATIONS:-$MAX_ITERATIONS}}
MODEL=${RALPH_MODEL:-$MODEL}
case $MAX_ITERATIONS in ''|*[!0-9]*) die "max iterations must be a number";; esac

cd "$REPO"
if [ -n "$(git status --porcelain)" ] && [ "${RALPH_ALLOW_DIRTY:-0}" != 1 ]; then
  die "working tree is not clean; commit or stash first (or set RALPH_ALLOW_DIRTY=1)"
fi

RUN_ID=$(date +%Y%m%d-%H%M%S)
START=$(date '+%Y-%m-%d %H:%M')
LOGS="$LOOP_DIR/logs"       # raw JSON per iteration; logs/ is gitignored by the loop's .gitignore
mkdir -p "$LOGS"

# ---- permissions ------------------------------------------------------------
# dontAsk mode: anything not on the allowlist is denied, nothing prompts.
ALLOW=(Read Glob Grep Edit Write
  "Bash($TEST_CMD)" "Bash($TEST_CMD *)"
  "Bash(git status*)" "Bash(git diff*)" "Bash(git log*)" "Bash(git show*)"
  "Bash(git add *)" "Bash(git mv *)" "Bash(git commit *)")
DENY=("Bash(git add -A*)" "Bash(git add --all*)" "Bash(git add .)" "Bash(git commit --amend*)"
  "Bash(git push*)" "Bash(git reset*)" "Bash(git checkout*)" "Bash(git rebase*)")
for p in ${DENY_PATHS[@]+"${DENY_PATHS[@]}"}; do
  DENY+=("Read(./$p)" "Read(./$p/**)" "Edit(./$p)" "Edit(./$p/**)" "Write(./$p)" "Write(./$p/**)" "Bash(*$p*)")
  if [ -e "$p" ]; then        # a symlink (like backlog/) also gets its real target denied
    real=$(cd "$p" 2>/dev/null && pwd -P || true)
    [ -n "$real" ] && DENY+=("Read(/$real/**)" "Edit(/$real/**)" "Write(/$real/**)" "Bash(*$real*)")
  fi
  if [ -L "$p" ]; then        # and its literal target, which can differ (~/Dropbox is itself a symlink)
    lit=$(readlink "$p")
    case "$lit" in /*) [ "$lit" != "$real" ] && DENY+=("Read(/$lit/**)" "Edit(/$lit/**)" "Write(/$lit/**)" "Bash(*$lit*)") ;; esac
  fi
done
ALLOW+=(${EXTRA_ALLOWED_TOOLS[@]+"${EXTRA_ALLOWED_TOOLS[@]}"})

CLAUDE_ARGS=(--output-format json --permission-mode dontAsk --permission-prompts none
  --allowedTools "${ALLOW[@]}" --disallowedTools "${DENY[@]}")
[ -n "$MODEL" ] && CLAUDE_ARGS+=(--model "$MODEL")
[ -n "$ITER_BUDGET_USD" ] && CLAUDE_ARGS+=(--max-budget-usd "$ITER_BUDGET_USD")

if [ "${RALPH_PRINT_CMD:-0}" = 1 ]; then   # show the exact command and exit
  printf 'claude -p "$(cat %s/PROMPT.md)"' "$REL"; printf ' %q' "${CLAUDE_ARGS[@]}"; echo
  exit 0
fi

# ---- helpers ----------------------------------------------------------------
unchecked() { grep -cE '^[[:space:]]*[-*] \[ \]' "$LOOP_DIR/SPEC.md" || true; }
tests_green() { bash -c "$TEST_CMD" >"$LOGS/$RUN_ID-tests.out" 2>&1; }
is_done() { [ "$(unchecked)" -eq 0 ] && tests_green; }
head_sha() { git rev-parse -q --verify HEAD 2>/dev/null || echo none; }

render_prompt() {
  local p
  p=$(cat "$LOOP_DIR/PROMPT.md")
  p=${p//\{\{LOOP\}\}/$LOOP}
  p=${p//\{\{LOOP_DIR\}\}/$REL}
  p=${p//\{\{TEST_CMD\}\}/$TEST_CMD}
  p=${p//\{\{RUN_ID\}\}/$RUN_ID}
  p=${p//\{\{ITERATION\}\}/$1}
  p=${p//\{\{MAX_ITERATIONS\}\}/$MAX_ITERATIONS}
  printf '%s' "$p"
}

# Append a line at the end of a "## <heading>" section of PROGRESS.md.
append_to_section() {
  local file="$LOOP_DIR/PROGRESS.md" tmp
  tmp=$(mktemp)
  awk -v h="## $1" -v line="$2" '
    { L[NR] = $0 }
    END {
      s = 0
      for (i = 1; i <= NR; i++) if (L[i] == h) { s = i; break }
      if (!s) { for (i = 1; i <= NR; i++) print L[i]; print ""; print h; print ""; print line; exit }
      e = NR + 1
      for (i = s + 1; i <= NR; i++) if (L[i] ~ /^## /) { e = i; break }
      last = s
      for (i = s + 1; i < e; i++) if (L[i] !~ /^[[:space:]]*$/) last = i
      for (i = 1; i <= NR; i++) { print L[i]; if (i == last) { if (last == s) print ""; print line } }
    }' "$file" >"$tmp" && mv "$tmp" "$file"
}

# ---- the loop ---------------------------------------------------------------
echo "ralph: loop '$LOOP' in $REPO, run $RUN_ID, cap $MAX_ITERATIONS, model ${MODEL:-default}"
used=0; spend=0; stuck=0; errors=0; outcome=""

while :; do
  if is_done; then outcome="done"; break; fi
  [ "$used" -ge "$MAX_ITERATIONS" ] && { outcome="cap reached"; break; }
  if [ -n "$RUN_BUDGET_USD" ] && awk -v s="$spend" -v b="$RUN_BUDGET_USD" 'BEGIN{exit !(s>=b)}'; then
    outcome="run budget reached"; break
  fi

  i=$((used + 1))
  before=$(head_sha)
  echo "ralph: iteration $i/$MAX_ITERATIONS ($(unchecked) unchecked spec items)"
  out="$LOGS/$RUN_ID-$i.json"
  set +e
  claude -p "$(render_prompt "$i")" "${CLAUDE_ARGS[@]}" >"$out" 2>"$LOGS/$RUN_ID-$i.err"
  rc=$?
  set -e
  used=$i

  cost=$(jq -r '.total_cost_usd // 0' "$out" 2>/dev/null || echo 0)
  spend=$(awk -v a="$spend" -v b="$cost" 'BEGIN{printf "%.4f", a+b}')
  is_err=$(jq -r '.is_error // false' "$out" 2>/dev/null || echo true)
  denials=$(jq -r '.permission_denials | length' "$out" 2>/dev/null || echo "?")
  echo "ralph:   rc=$rc cost=\$$cost total=\$$spend permission denials=$denials"

  if [ "$rc" -ne 0 ] || [ "$is_err" = true ]; then
    errors=$((errors + 1))
    [ "$errors" -ge "$ERROR_LIMIT" ] && { outcome="stopped: claude failed $errors times in a row (see $REL/logs/$RUN_ID-$i.*)"; break; }
  else
    errors=0
  fi

  if [ "$(head_sha)" = "$before" ]; then
    stuck=$((stuck + 1))
    [ "$stuck" -ge "$STUCK_LIMIT" ] && { outcome="stopped: no commit for $stuck iterations"; break; }
  else
    stuck=0
  fi
done

# ---- record the run ---------------------------------------------------------
append_to_section "Runs" "- $RUN_ID: started $START, $used/$MAX_ITERATIONS iterations, model ${MODEL:-default}, outcome: $outcome ($(unchecked) unchecked)"
append_to_section "Spend" "- $RUN_ID: \$$spend total_cost_usd over $used iterations"
echo "ralph: $outcome after $used iterations, spend \$$spend"

if [ "$COMMIT_SUMMARY" = 1 ]; then
  git add "$REL/PROGRESS.md"
  git commit -q -m "ralph($LOOP): run $RUN_ID, $used iterations, $outcome" -- "$REL/PROGRESS.md" || true
fi
[ "$outcome" = "done" ]
