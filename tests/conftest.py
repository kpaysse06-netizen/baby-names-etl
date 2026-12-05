from pathlib import Path

import pytest

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"


@pytest.fixture
def sample_dir() -> Path:
    return SAMPLE_DIR


@pytest.fixture
def messy_dir(tmp_path: Path) -> Path:
    """A tiny SSA-format directory containing rows the transform must reject or fix."""
    (tmp_path / "yob2000.txt").write_text(
        "Emma,F,100\n"
        "  emma ,f,50\n"      # whitespace/case variant -> merges with Emma
        "Noah,M,80\n"
        "Ava,F,100\n"         # ties Emma's original count before merge
        "Bad1,F,10\n"         # non-letter name -> dropped
        "Zed,X,10\n"          # invalid sex -> dropped
        "Liam,M,abc\n"        # non-numeric count -> dropped
        "Mia,F,0\n"           # zero count -> dropped
        "Short,F\n"           # missing count -> dropped
        "\n"
    )
    (tmp_path / "yob2001.txt").write_text("Emma,F,300\nNoah,M,80\n")
    (tmp_path / "notes.txt").write_text("not a data file\n")
    return tmp_path
