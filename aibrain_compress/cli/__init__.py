"""
CLI entry point for aibrain-compress.

Usage:
    aibrain-compress git status
    aibrain-compress -- git status
    aibrain-compress init
    aibrain-compress config
"""
from aibrain_compress import main


def cli() -> None:
    """Entry point registered in pyproject.toml."""
    main()


if __name__ == '__main__':
    cli()
