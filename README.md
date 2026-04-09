# aibrain-compress

Pure Python token compression for AI agent CLI output. Zero telemetry.

AI coding agents burn tokens on verbose CLI output -- git progress bars, test suite pass lines, pip download indicators. **aibrain-compress** strips the noise and keeps the signal, cutting token usage by 40-99% depending on the command.

No dependencies. No network calls. No telemetry. Just Python stdlib.

## Install

```bash
pip install aibrain-compress
```

## Quick start

```python
from aibrain_compress import compress

raw = subprocess.run(['git', 'status'], capture_output=True, text=True).stdout
compressed = compress(['git', 'status'], raw)
# Hint lines stripped, file names preserved, 50%+ smaller
```

Or from the command line:

```bash
# Wrap mode: run command and compress output
aibrain-compress git status

# Pipe mode: compress stdin
git status | aibrain-compress -- git status
```

## Shell hook

Install a shell hook so `git`, `pytest`, and other commands auto-compress:

```bash
aibrain-compress init          # install hook
aibrain-compress uninstall     # remove hook
```

The hook wraps `git` as a shell function that captures output, pipes it through `aibrain-compress`, and preserves the original exit code. Works in bash and PowerShell.

## What it compresses

| Category | Commands | What it does | Typical savings |
|----------|----------|-------------|-----------------|
| **Git** | status, diff, log, push, pull, commit, add, fetch, stash, branch, show | Strips hints, progress bars, object counting. Reduces diff context to change lines only. Caps log at 20 entries. | 50-87% |
| **Tests** | pytest, vitest, jest, cargo test, go test | Strips all passing output. Shows only failures + summary. Collapses stack traces. | 90-99% |
| **Build** | tsc, eslint, cargo build, prettier, next build | Keeps errors and warnings only. Deduplicates repeated error patterns. | 40-80% |
| **Docker** | ps, images, logs | Compacts tables. Deduplicates log lines. | 40-70% |
| **Pip** | list, install | Strips progress bars. Shows package count summary. | 60-80% |
| **Environment** | env, printenv | Shows key count only, no values. Redacts sensitive vars. | 85%+ |
| **JSON** | cat *.json | Shows structure (keys + types) without values. | 40-70% |
| **Python** | tracebacks | Collapses frame chain to one-line format. | 50-70% |

Everything else gets generic compression: deduplication, noise stripping, stack frame collapse.

## Detailed savings

| Category | Commands | Typical Savings |
|----------|----------|-----------------|
| Tests | pytest, vitest, cargo test | 90-99% |
| Build (eslint, large) | eslint | 60-80% |
| Build (tsc) | tsc | 40-55% |
| Build (cargo, prettier, next) | cargo build, prettier, next build | 70-87% |
| Git push (with progress bars) | git push | 80-87% |
| Git push (clean) | git push | ~63% |
| Git status | git status | 50-60% |
| Git diff | git diff | 40-80% (density-dependent) |
| Git add/pull/fetch/stash | summary-only filter | 80%+ |
| Pip install | pip install | 60-80% |
| Environment | env, printenv | 85%+ |

## Configuration

### Interactive menu

```bash
aibrain-compress config
```

Opens a checklist menu to enable/disable compression per category (git, tests, build, docker, pip, env, json, tracebacks).

### Environment variables

```bash
AIBRAIN_COMPRESS_DISABLE=1              # Disable ALL compression
AIBRAIN_COMPRESS_DISABLE_GIT=1          # Disable git compression
AIBRAIN_COMPRESS_DISABLE_TEST=1         # Disable test-runner compression
AIBRAIN_COMPRESS_DISABLE_BUILD=1        # Disable build-tool compression
AIBRAIN_COMPRESS_DIFF_CONTEXT=2         # Show 2 lines of diff context (default: 0)
```

### Config file

`~/.aibrain/compress.toml`:

```toml
[compress]
enabled = true

[compress.git]
enabled = true

[compress.env]
enabled = false   # keep raw env output
```

Precedence: env var > config file > default (all enabled).

### Learning log

Set `AIBRAIN_COMPRESS_LEARN_LOG=/path/to/raw.log` to capture raw output before compression. Useful for building training datasets. Rotates at 10MB. Secrets are automatically redacted.

## Security

- `printenv VARNAME` output is unconditionally redacted (bare values cannot be classified)
- Environment variable values are never included in compressed output
- JSON scalar values are replaced with type placeholders (`<string>`, `<number>`, etc.)
- The learning log redacts lines matching `TOKEN`, `KEY`, `SECRET`, `PASSWORD`, `API`, `PWD` patterns

## How it compares to RTK

[RTK](https://github.com/nicholascjohnson/rtk) is a Rust-based token compressor for CLI output. Here is how aibrain-compress differs:

| | aibrain-compress | RTK |
|---|---|---|
| Language | Pure Python (stdlib only) | Rust binary |
| Dependencies | Zero | Requires Rust toolchain or prebuilt binary |
| Telemetry | None | None |
| License | MIT | MIT |
| Install | `pip install aibrain-compress` | cargo install or download binary |
| Python API | `from aibrain_compress import compress` | Subprocess only |
| Config | TOML file + env vars + interactive menu | TOML file |
| Shell hook | Auto-install for bash/PowerShell | Manual setup |
| Test runners | pytest, vitest, jest, cargo test, go test | pytest, cargo test |
| Build tools | tsc, eslint, prettier, next, cargo | tsc, cargo |
| Docker | ps, images, logs | No |
| Pip/npm | install, list | No |
| Env/JSON | env, printenv, cat *.json | No |
| Secret redaction | Automatic in learning log + env output | No |

aibrain-compress is written in Python because AI agents already run in Python environments. No extra binary to install, no cross-compilation, no platform-specific builds. If you have Python, you have aibrain-compress.

## API reference

```python
from aibrain_compress import compress

result: str = compress(
    command=['git', 'status'],  # argv of the command that produced the output
    output='On branch main\n...',  # raw stdout+stderr string
)
```

`compress()` never raises. On any internal error, it returns the original output unchanged.

## Part of the AIBrain ecosystem

aibrain-compress is a standalone component of [AIBrain](https://myaibrain.org) -- a self-improving portable brain for AI agents. Use it independently or as part of the full AIBrain stack.

## License

MIT. Copyright 2026 DeckerOps.
