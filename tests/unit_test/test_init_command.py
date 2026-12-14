import json
from pathlib import Path

import pytest
import subprocess


def test_init_works(tmp_path: Path) -> None:

    path = tmp_path / "config.json"
    path.write_text(json.dumps({"name": "example", "object": False}))

    subprocess.run(["cfglock", "init", str(path)], check=True)

    with open(path, "r") as f:
        output = json.load(f)

    # tests for config.json
    assert "name" in output
    assert output["object"] is False
    lock_file_path = tmp_path / "config.lock.json"
    with open(lock_file_path, "r") as f:
        output = json.load(f)

    # tests for config.lock.json (should match the input config.json)
    assert "name" in output
    assert output["object"] is False


def test_init_path_already_exits(runner_with_lockfile) -> None:

    result = subprocess.run(
        ["cfglock", "init", "not_needed.json"], capture_output=True, text=True
    )

    # confirming the files contents, as to not overwrite anything
    with open(runner_with_lockfile, "r") as f:
        output = f.read()

    # the lock fixture is now derived from the YAML fixture; check a known key
    assert "app_settings" in str(output)

    stderr_lower = result.stderr.lower()
    assert "file already exists" in stderr_lower


@pytest.mark.parametrize(
    "input_arg, expected_text",
    [
        ("not_available_path", "read the file"),
        ("not_supported.toml", "not able to read the file"),
    ],
    ids=["ValueError path error", "ValueError unsupported file"],
)
def test_init_not_possible_operations(
    input_arg: str,
    expected_text: str,
    tmp_path: Path,
) -> None:

    path = tmp_path / input_arg
    result = subprocess.run(
        ["cfglock", "init", str(path)], capture_output=True, text=True
    )

    assert not path.exists()
    assert result.returncode == 1

    stderr_lower = result.stderr.lower()
    assert expected_text in stderr_lower
