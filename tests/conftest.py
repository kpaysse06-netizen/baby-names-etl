"""Shared fixtures.

tests/fixtures/messy/ is a tiny, fixed input in SSA format with known problems:

yob2000.txt
    Emma,F,100        valid
      emma ,f,50      valid after trimming/capitalizing -> merges with Emma (150)
    Noah,M,80         valid
    Ava,F,100         valid
    Bad1,F,10         rejected: name contains a digit
    Zed,X,10          rejected: sex is not F or M
    Liam,M,abc        rejected: count is not a number
    Mia,F,0           rejected: count is not positive
    Short,F           rejected: count is missing
    (blank line)      skipped by extract
yob2001.txt
    Emma,F,300
    Noah,M,80
notes.txt             not a yobYYYY.txt file -> ignored by extract
"""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def messy_dir() -> Path:
    return ROOT / "tests" / "fixtures" / "messy"


@pytest.fixture
def sample_dir() -> Path:
    return ROOT / "data" / "sample"


@pytest.fixture
def expected_output_dir() -> Path:
    return ROOT / "data" / "expected_output"
