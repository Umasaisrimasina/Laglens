"""Fixture helpers for parser tests."""
import glob
import os

FX = os.path.join(os.path.dirname(__file__), "..", "fixtures")


def read(name: str) -> str:
    with open(os.path.join(FX, name)) as f:
        return f.read()


def real(pattern: str) -> list[str]:
    """Paths of fixtures/real_* files matching the pattern (empty when absent)."""
    return sorted(glob.glob(os.path.join(FX, pattern)))
