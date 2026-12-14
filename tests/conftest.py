import json
import yaml
from pathlib import Path

from typing import Generator
import pytest


@pytest.fixture
def fixture_dir() -> Generator[Path, None, None]:
    yield Path(__file__).resolve().parent / "test_files"


@pytest.fixture
def runner_with_lockfile(fixture_dir: Path, tmp_path: Path) -> Path:

    fixture_file = fixture_dir / "config.yaml"

    with open(fixture_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    path = tmp_path / "config.lock.json"
    data.setdefault("version", 1)
    path.write_text(json.dumps(data))

    yield path
