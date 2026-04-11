"""
aibrain_compress.cli_utils — Shared CLI utilities.

Provides cross-platform single-keypress input for the interactive
compression settings menu. Vendored from the parent AIBrain package to
keep aibrain-compress fully self-contained (stdlib only, no external
dependencies).
"""
from __future__ import annotations

import sys


def _getch() -> str:
    """Read a single keypress without echo. Cross-platform (Windows + Unix)."""
    try:
        import msvcrt  # Windows
        return msvcrt.getwch()
    except ImportError:
        import tty
        import termios
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            return sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
