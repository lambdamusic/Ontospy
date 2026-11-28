# Ralph loops

A Ralph loop runs headless Claude Code (`claude -p`) again and again against one fixed `PROMPT.md`. Each iteration starts with no memory: it reads `SPEC.md` and `PROGRESS.md`, takes the first failing test or the first unchecked spec item, does it, runs the tests, ticks the item, appends a line to the "Log" in `PROGRESS.md` and commits. The background is in the ontospy-ios repo's `docs/plan.md`, § "Delivery" (github.com/lambdamusic/ontospy-ios).

## Layout

```
ralph/
  loop.sh            the runner, shared by every loop in this repo
  _template/         copy this to start a loop
    PROMPT.md        the prompt every iteration gets (generic, with {{placeholders}})
    SPEC.md          what to build: goal, constraints, a `- [ ]` checklist
    PROGRESS.md      Runs, Spend, Log, Raised
    loop.conf        TEST_CMD and the other settings
    .gitignore       ignores logs/
  <loop>/            one dir per loop, e.g. ralph/exporter/
    logs/            raw `claude -p` JSON and test output per iteration (not committed)
```

There is one `loop.sh` per repo rather than one per loop, so a fix to the runner reaches every loop. It takes the loop dir as its argument and reads the per-loop settings from `loop.conf`.

## Starting a loop

1. Copy the template: `cp -R ralph/_template ralph/<loop>`. In another repo (the exporter loop runs in Ontospy), copy `ralph/loop.sh` and `ralph/_template/` there first, then do the same.
2. Write `SPEC.md` by hand: small items, each one testable, in the order they should be built. This is the backlog item for the loop.
3. Set `TEST_CMD` in `loop.conf` (e.g. `pytest -q`, `swift test`). Add `EXTRA_ALLOWED_TOOLS` only if the agent needs another command. Put the loop's name in the `PROGRESS.md` title.
4. Leave `PROMPT.md` alone unless the loop really needs something extra; the runner fills in `{{LOOP}}`, `{{LOOP_DIR}}`, `{{TEST_CMD}}`, `{{RUN_ID}}`, `{{ITERATION}}` and `{{MAX_ITERATIONS}}`.
5. Commit, so the working tree is clean (the runner refuses to start otherwise), then run from anywhere in the repo:

```
ralph/loop.sh ralph/<loop>              # up to 20 iterations
ralph/loop.sh ralph/<loop> 5            # cap of 5 for this run
RALPH_MODEL=haiku ralph/loop.sh ralph/<loop> 3
RALPH_PRINT_CMD=1 ralph/loop.sh ralph/<loop>   # print the claude command and exit
```

After the run, move anything under "Raised" into the backlog and delete it from `PROGRESS.md`. When the loop is finished, close its backlog item with a link to `PROGRESS.md`.

## How a run works

- **Stop condition.** Before each iteration the runner counts `- [ ]` lines in `SPEC.md` and runs `TEST_CMD`. If there are none left and the tests pass, it stops with outcome `done`. It also stops at the iteration cap (20 by default; second argument, `RALPH_MAX_ITERATIONS` or `MAX_ITERATIONS` in `loop.conf`), after `STUCK_LIMIT` iterations in a row with no new commit, after two failed `claude` calls in a row, or when `RUN_BUDGET_USD` is reached. The exit status is 0 only for `done`.
- **Spend.** `claude -p --output-format json` returns `total_cost_usd` for each call. The runner sums it over the run and writes one line under "Spend"; the per-iteration figures are in `logs/`. The figure is Claude Code's own estimate at list price, so on a subscription it is a notional cost, not a bill.
- **Records.** The runner writes the "Runs" and "Spend" lines and commits `PROGRESS.md` at the end. The agent writes "Log" and "Raised" and makes one commit per iteration, named after the spec item: `ralph(<loop>): <item>`.
- **Permissions.** No `--dangerously-skip-permissions`. The runner uses `--permission-mode dontAsk` (anything not allowed is refused, nothing prompts) with an allowlist: Read, Glob, Grep, Edit, Write, the test command, and `git status|diff|log|show|add|mv|commit`. It denies `git add -A`, `git add .`, amend, push, reset, checkout and rebase. For each path in `DENY_PATHS` (default `backlog`) it denies Read, Edit and Write, any shell command that mentions it, and the same for a symlink's real target. `PROMPT.md` says the same in words.
- **Shell commands must be plain.** A compound command (`cmd | tail`, `cmd; echo $?`) does not match the allowlist and is denied, so the prompt tells the agent to run each command on its own.

## Notes

- Requires `claude`, `git` and `jq`; works with macOS's bash 3.2.
- User and project Claude Code settings still load, so allow rules there widen the allowlist; the deny rules win either way.
- Pick the model per loop in `loop.conf`; a cheap one (`haiku`) is fine for trying out the harness.
