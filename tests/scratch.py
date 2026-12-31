"""Project-local temporary storage shared by discovery and single-test entry points."""
from pathlib import Path


def fixture_root():
    folder = Path(__file__).resolve().parents[1] / "temp"
    folder.mkdir(exist_ok=True)
    return folder
