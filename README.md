# Claude Hooks Demo

A small, tested project that shows how [Claude Code hooks](https://docs.claude.com/en/docs/claude-code/hooks)
work. Hooks are shell commands Claude Code runs at fixed points in its
lifecycle — before a tool runs, after a file is edited, when a session starts,
when you submit a prompt. This repo wires up **five** of those events with
dependency-free Python scripts you can read in a minute each.

Nothing here is fancy on purpose. It is meant to be copied from.

---

## How a hook actually works

Every hook is just a program. Claude Code:

1. Runs the command listed in `.claude/settings.json` for a given event.
2. Pipes a **JSON payload** describing the event to the program's **stdin**.
3. Reads the program's **exit code** and **stdout** to decide what to do next.

The two things a hook can send back:

| Channel | Meaning |
|---|---|
| **Exit code `0`** | Allow / continue. |
| **Exit code `2`** | Block the action. Whatever the hook wrote to **stderr** is shown to the agent as the reason. |
| **stdout JSON** | For context hooks, a `hookSpecificOutput.additionalContext` string is appended to what the agent sees. |

That contract is the whole model. Everything in `hooks/` is a variation on it.

---

## The hooks in this repo

All five are configured in [`.claude/settings.json`](.claude/settings.json) and
implemented in [`hooks/`](hooks/).

### 1. `guard_bash.py` — `PreToolUse` (matcher: `Bash`)

**Purpose:** stop obviously destructive shell commands *before* they run.

Before Claude runs any `Bash` command, this hook receives the command and
checks it against a short deny-list — `rm -rf`, fork bombs, `mkfs`,
`dd of=/dev/…`, raw-disk redirects, and non-lease `git push --force`. On a
match it exits `2`, which cancels the command and tells the agent why.

```
$ echo '{"tool_name":"Bash","tool_input":{"command":"rm -rf /"}}' | hooks/guard_bash.py; echo "exit=$?"
Blocked by guard-bash hook.
...
exit=2
```

The rules are intentionally conservative — `rm build/output.txt` and
`git push --force-with-lease` both pass — so the guard never nags during normal
work.

### 2. `format_file.py` — `PostToolUse` (matcher: `Edit|Write`)

**Purpose:** auto-format a file the moment Claude finishes editing it.

After an `Edit` or `Write`, the hook looks up a formatter for the file's
extension (`ruff` for `.py`, `prettier` for JS/TS/JSON/Markdown). If that
formatter is installed it runs it; if not, it does nothing and exits `0`. A
formatting step must never turn a successful edit into a failure, so a missing
tool is skipped silently.

### 3. `inject_context.py` — `SessionStart` **and** `PreCompact`

**Purpose:** keep a small, always-fresh orientation in front of the agent.

At session start — and again just before a compaction, which would otherwise
drop it — this hook injects the current **git branch** plus the contents of
[`.claude-context.md`](.claude-context.md) via `additionalContext`. Edit that
markdown file to change what every session begins with. Binding the same script
to `PreCompact` is what makes the context *survive* a long conversation instead
of being set once and lost.

### 4. `tag_prompt.py` — `UserPromptSubmit`

**Purpose:** inspect each prompt before the agent sees it.

When your prompt looks like it contains a credential (an API key, AWS key,
GitHub token, or a PEM private key), the hook injects a note telling the agent
not to echo, store, or commit it. It only annotates — it never blocks — so it is
a safe example of read-only prompt inspection.

---

## Project layout

```
claude-hooks-demo/
├── .claude/
│   └── settings.json      # wires each event to a hook script
├── hooks/
│   ├── _shared.py         # the stdin/stdout/exit-code boundary (I/O only)
│   ├── guard_bash.py      # PreToolUse   — block dangerous Bash
│   ├── format_file.py     # PostToolUse  — format the edited file
│   ├── inject_context.py  # SessionStart + PreCompact — inject context
│   └── tag_prompt.py      # UserPromptSubmit — flag leaked secrets
├── tests/                 # one test module per hook
├── .claude-context.md     # notes injected at session start (edit me)
└── pyproject.toml         # pytest config
```

### One idea worth stealing: pure core, thin shell

Each hook splits into two parts:

- a **pure decision function** — `evaluate`, `formatter_for`, `build_context`,
  `scan` — that takes plain values and returns plain values, with no I/O; and
- a thin **`main()`** that reads the payload, calls the pure function, and maps
  the result to an exit code or stdout.

All the stdin/stdout plumbing lives once in [`hooks/_shared.py`](hooks/_shared.py).
That is the Dependency Rule at small scale: the I/O boundary depends on the pure
core, never the reverse. It is also why the tests are trivial — they call the
pure functions directly and never mock a pipe.

---

## Running the tests

```bash
pip install pytest
pytest
```

`pyproject.toml` puts `hooks/` on the path, so the tests import each hook
module directly. Each hook has its own test module in `tests/`, covering the
pure decision function plus, for the guard, the real stdin → exit-code contract.

---

## Trying it against real Claude Code

1. Copy `.claude/settings.json` and the `hooks/` folder into any project (or
   open this repo directly).
2. Make the hook scripts executable: `chmod +x hooks/*.py`.
3. Start `claude` in that directory. `$CLAUDE_PROJECT_DIR` in the settings
   resolves to the project root.
4. Ask Claude to run `rm -rf` something and watch `guard_bash.py` veto it; edit
   a `.py` file and watch `format_file.py` tidy it; start a fresh session and
   see the injected project context.

To disable a hook, delete its block from `.claude/settings.json`. To add one,
copy an existing script, give it a pure decision function, and point a new
event at it.
