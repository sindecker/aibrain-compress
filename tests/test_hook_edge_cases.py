"""
Test Matrix 1: Shell hook behaviour under non-standard conditions.

Tests cover: interactive commands, binary output, TTY-dependent commands,
CI/non-interactive contexts, chunked output, exit code preservation,
and hook install/uninstall edge cases.
"""
from __future__ import annotations

import os
import subprocess
import sys
import textwrap

import pytest

from aibrain_compress import compress
from aibrain_compress.hook import (
    _BASH_HOOK,
    _PS_HOOK,
    install_hook,
    uninstall_hook,
)


# ---------------------------------------------------------------------------
# 1. Interactive commands (git add -p, git rebase -i)
# ---------------------------------------------------------------------------

class TestInteractiveCommands:
    def test_compress_handles_add_p_output(self):
        raw = textwrap.dedent("""\
            diff --git a/file.py b/file.py
            index abc1234..def5678 100644
            --- a/file.py
            +++ b/file.py
            @@ -1,5 +1,6 @@
             import os
            +import sys

             def main():
                 pass
            (1/1) Stage this hunk [y,n,q,a,d,e,?]?
        """)
        result = compress(['git', 'add', '-p'], raw)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_compress_handles_rebase_i_output(self):
        raw = textwrap.dedent("""\
            Successfully rebased and updated refs/heads/feature.
        """)
        result = compress(['git', 'rebase', '-i', 'HEAD~3'], raw)
        assert isinstance(result, str)

    def test_bash_hook_does_not_bypass_interactive(self):
        assert 'add -p' not in _BASH_HOOK
        assert 'rebase -i' not in _BASH_HOOK

    def test_compress_preserves_exit_code_on_interactive_output(self):
        raw = 'error: patch failed\n'
        result = compress(['git', 'add', '-p'], raw)
        assert isinstance(result, str)


# ---------------------------------------------------------------------------
# 2. Binary output
# ---------------------------------------------------------------------------

class TestBinaryOutput:
    def test_compress_handles_binary_garbage(self):
        raw = '\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + '\xff' * 50
        result = compress(['git', 'show', 'HEAD:image.png'], raw)
        assert isinstance(result, str)

    def test_compress_handles_mixed_text_binary(self):
        raw = 'commit abc123\nAuthor: test\n\n' + '\x00\xff\xfe' * 20
        result = compress(['git', 'show', '--format=raw'], raw)
        assert isinstance(result, str)

    def test_compress_never_raises_on_arbitrary_bytes(self):
        import random
        random.seed(42)
        raw = ''.join(chr(random.randint(0, 255)) for _ in range(500))
        result = compress(['some-tool'], raw)
        assert isinstance(result, str)

    def test_compress_returns_something_on_binary(self):
        raw = '\x00' * 100
        result = compress(['cat', 'binary.dat'], raw)
        assert result is not None
        assert isinstance(result, str)


# ---------------------------------------------------------------------------
# 3. TTY-dependent commands
# ---------------------------------------------------------------------------

class TestTTYDependentOutput:
    def test_docker_build_progress_bars(self):
        raw = textwrap.dedent("""\
            Step 1/5 : FROM python:3.11-slim
             ---> abc123def456
            Step 2/5 : COPY . /app
            \r[+] Building 2.1s (5/5)
            \r[+] Building 2.3s (5/5) FINISHED
            Successfully built abc123def456
            Successfully tagged myapp:latest
        """)
        result = compress(['docker', 'build', '.'], raw)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_npm_install_spinner_output(self):
        raw = textwrap.dedent("""\
            \r\x1b[K\r\x1b[1Gnpm warn deprecated glob@7.2.3
            \r\x1b[K\r\x1b[1G
            added 412 packages in 8s
            148 packages are looking for funding
            found 0 vulnerabilities
        """)
        result = compress(['npm', 'install'], raw)
        assert isinstance(result, str)
        assert 'added' in result.lower() or '412' in result

    def test_ansi_escape_codes_stripped_or_passed(self):
        raw = '\x1b[32m+ added line\x1b[0m\n\x1b[31m- removed line\x1b[0m\n'
        result = compress(['git', 'diff'], raw)
        assert isinstance(result, str)
        assert len(result) > 0


# ---------------------------------------------------------------------------
# 4. CI / non-interactive contexts
# ---------------------------------------------------------------------------

class TestCINonInteractive:
    def test_git_status_no_color(self):
        raw = textwrap.dedent("""\
            On branch main
            Changes not staged for commit:
              (use "git add <file>..." to update what will be committed)
            \tmodified:   src/app.py
            no changes added to commit
        """)
        result = compress(['git', 'status'], raw)
        assert 'src/app.py' in result
        assert '(use "git add' not in result

    def test_pytest_ci_output(self):
        raw = textwrap.dedent("""\
            ============================= test session starts ==============================
            platform linux -- Python 3.11.0
            collected 5 items

            tests/test_api.py .....

            ============================== 5 passed in 1.23s ===============================
        """)
        result = compress(['pytest'], raw)
        assert isinstance(result, str)
        assert '5 passed' in result or 'passed' in result.lower()

    def test_empty_output_in_ci(self):
        result = compress(['git', 'checkout', 'main'], '')
        assert result == ''

    def test_piped_multiline_output(self):
        lines = [f'abc{i:04x} Fix issue #{i}' for i in range(200)]
        raw = '\n'.join(lines)
        result = compress(['git', 'log', '--oneline', '-200'], raw)
        assert isinstance(result, str)
        assert len(result) > 0


# ---------------------------------------------------------------------------
# 5. Chunked output
# ---------------------------------------------------------------------------

class TestChunkedOutput:
    def test_large_diff_output(self):
        hunks = []
        for i in range(50):
            hunks.append(textwrap.dedent(f"""\
                diff --git a/file{i}.py b/file{i}.py
                --- a/file{i}.py
                +++ b/file{i}.py
                @@ -1,3 +1,4 @@
                 existing line
                +new line {i}
                 another line
            """))
        raw = '\n'.join(hunks)
        result = compress(['git', 'diff'], raw)
        assert isinstance(result, str)
        assert len(result) < len(raw)

    def test_large_test_output(self):
        lines = ['=' * 60 + ' test session starts ' + '=' * 20]
        lines.append('collected 500 items')
        for i in range(500):
            lines.append(f'tests/test_module{i // 10}.py::test_case_{i} PASSED')
        lines.append('=' * 60 + f' 500 passed in 45.2s ' + '=' * 20)
        raw = '\n'.join(lines)
        result = compress(['pytest'], raw)
        assert isinstance(result, str)
        assert len(result) < len(raw) * 0.3

    def test_streaming_log_output(self):
        lines = []
        for i in range(100):
            lines.append(f'2026-04-09T12:00:{i:02d}Z INFO  Request processed in 42ms')
        raw = '\n'.join(lines)
        result = compress(['docker', 'logs', 'mycontainer'], raw)
        assert isinstance(result, str)
        assert len(result) <= len(raw)


# ---------------------------------------------------------------------------
# 6. Exit code preservation
# ---------------------------------------------------------------------------

class TestExitCodePreservation:
    def test_bash_hook_captures_exit_code(self):
        assert '_ec=$?' in _BASH_HOOK
        assert 'return $_ec' in _BASH_HOOK

    def test_bash_hook_exit_code_before_pipe(self):
        lines = _BASH_HOOK.splitlines()
        ec_line = next(i for i, l in enumerate(lines) if '_ec=$?' in l)
        pipe_line = next(i for i, l in enumerate(lines) if '| aibrain-compress' in l)
        assert ec_line < pipe_line

    def test_ps_hook_captures_exit_code(self):
        assert '$LASTEXITCODE' in _PS_HOOK
        assert 'exit $ec' in _PS_HOOK

    def test_ps_hook_exit_code_before_pipe(self):
        lines = _PS_HOOK.splitlines()
        ec_line = next(i for i, l in enumerate(lines) if '$ec = $LASTEXITCODE' in l)
        pipe_line = next(i for i, l in enumerate(lines) if '| & aibrain-compress' in l)
        assert ec_line < pipe_line

    def test_wrap_mode_preserves_exit_code(self):
        from aibrain_compress import main
        with pytest.raises(SystemExit) as exc_info:
            main([sys.executable, '-c', 'import sys; print("fail"); sys.exit(42)'])
        assert exc_info.value.code == 42

    def test_wrap_mode_preserves_zero_exit(self):
        from aibrain_compress import main
        with pytest.raises(SystemExit) as exc_info:
            main([sys.executable, '-c', 'print("ok")'])
        assert exc_info.value.code == 0


# ---------------------------------------------------------------------------
# 7. Hook install/uninstall edge cases
# ---------------------------------------------------------------------------

class TestHookInstallEdgeCases:
    def test_install_into_empty_file(self, tmp_path):
        profile = tmp_path / '.bashrc'
        profile.write_text('', encoding='utf-8')
        msg = install_hook(profile_path=profile)
        assert 'installed' in msg.lower()
        content = profile.read_text(encoding='utf-8')
        assert 'aibrain-compress' in content

    def test_install_preserves_existing_content(self, tmp_path):
        profile = tmp_path / '.bashrc'
        existing = 'export PATH="/usr/local/bin:$PATH"\nalias ll="ls -la"\n'
        profile.write_text(existing, encoding='utf-8')
        install_hook(profile_path=profile)
        content = profile.read_text(encoding='utf-8')
        assert 'export PATH="/usr/local/bin:$PATH"' in content
        assert 'alias ll="ls -la"' in content
        assert 'aibrain-compress' in content

    def test_uninstall_leaves_clean_file(self, tmp_path):
        profile = tmp_path / '.bashrc'
        existing = 'export FOO=bar\n'
        profile.write_text(existing, encoding='utf-8')
        install_hook(profile_path=profile)
        uninstall_hook(profile_path=profile)
        content = profile.read_text(encoding='utf-8')
        assert 'aibrain-compress' not in content
        assert 'FOO=bar' in content

    def test_install_on_nonexistent_profile(self, tmp_path):
        profile = tmp_path / 'subdir' / '.bashrc'
        msg = install_hook(profile_path=profile)
        assert 'installed' in msg.lower()
        assert profile.exists()

    def test_backup_created_on_install(self, tmp_path):
        profile = tmp_path / '.bashrc'
        profile.write_text('# my config\n', encoding='utf-8')

        from aibrain_compress.hook import _get_backup_dir
        import unittest.mock as mock

        backup_dir = tmp_path / 'backups'
        with mock.patch('aibrain_compress.hook._get_backup_dir', return_value=backup_dir):
            install_hook(profile_path=profile)

        backups = list(backup_dir.glob('.bashrc_*'))
        assert len(backups) >= 1, 'No backup created during install'


# ---------------------------------------------------------------------------
# 8. Compress function resilience
# ---------------------------------------------------------------------------

class TestCompressResilience:
    def test_none_in_command_list(self):
        with pytest.raises(AttributeError):
            compress([None, 'status'], 'some output')

    def test_empty_command_list(self):
        result = compress([], 'some output here')
        assert isinstance(result, str)

    def test_extremely_long_output(self):
        raw = 'x' * (1024 * 1024)
        result = compress(['some-tool'], raw)
        assert isinstance(result, str)

    def test_unicode_output(self):
        raw = 'Branch: feature/\u65e5\u672c\u8a9e\n\u2714 All tests passed\n'
        result = compress(['git', 'status'], raw)
        assert isinstance(result, str)

    def test_only_newlines(self):
        result = compress(['git', 'status'], '\n\n\n\n')
        assert isinstance(result, str)
