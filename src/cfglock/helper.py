import filecmp
import json
import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar, Any
from collections.abc import Mapping
import sys

import yaml
from dotenv import load_dotenv

from cfglock.validator import (
    ConfigLockError,
    ValidationContext,
    keys_to_ignore,
    walk_yaml_in_order,
    walk_yaml_with_no_order,
)

load_dotenv()
CONFIG_LOG_FILE_PATH: str = os.environ.get("CONFIG_LOG_FILE_PATH", "config.lock.json")


type MappingValue = dict[str, Any]


class FileReader[T: Mapping[str, Any]](ABC):
    @abstractmethod
    def read(self, file_path: str) -> T:
        """Reads the appropriate file."""
        pass


class YamlReader(FileReader[MappingValue]):
    def read(self, file_path: str) -> MappingValue:
        # TODO: i belive thsi can also return back a list with no dict actually...
        with open(file_path, "r") as f:
            data = yaml.safe_load(f) or {}

            if not isinstance(data, dict):
                raise TypeError(
                    f"Expected YAML object/dict in {file_path}, got {type(data).__name__}"
                )
        print("Successfully read file", file=sys.stderr)
        return data


class JsonReader(FileReader[MappingValue]):
    def read(self, file_path: str) -> MappingValue:
        with open(file_path, "r") as f:
            data = json.load(f) or {}

            if not isinstance(data, dict):
                raise TypeError(
                    f"Expected JSON in {file_path}, got {type(data).__name__}"
                )

        print("Successfully read file", file=sys.stderr)
        return data


class FileReaderFactory:
    reader: ClassVar[dict[str, FileReader[MappingValue]]] = {
        ".yaml": YamlReader(),
        ".yml": YamlReader(),
        ".json": JsonReader(),
    }

    @classmethod
    def load(cls, file_path: str) -> MappingValue:
        """Loads the relevant filetype.
        args
            file_path(str): str representation of file path.
        returns
            a dictionary with the contents of the file
        """

        path = Path(file_path)
        suffix = path.suffix.lower()

        reader = cls.reader.get(suffix)

        if not reader:
            print(
                f"File not suppported: {suffix}. Use .yaml, .yml, or .json.",
                err=True,
            )
            raise ValueError("Error not able to read the file")

        print(f"Reading {file_path}...", file=sys.stderr)
        return reader.read(file_path)


def check_file_identicality(
    file_path: str, config_file_path: str = CONFIG_LOG_FILE_PATH
) -> bool:
    """Checks if files are identical, if they are it returns True, False otherwise"""
    try:
        a = FileReaderFactory.load(file_path)
        b = FileReaderFactory.load(config_file_path)

        # metadata we do not care about
        if isinstance(a, dict):
            a = {k: v for k, v in a.items() if k not in keys_to_ignore}
        if isinstance(b, dict):
            b = {k: v for k, v in b.items() if k not in keys_to_ignore}

        if a == b:
            return True
        filecmp.clear_cache()
        res = filecmp.cmp(file_path, config_file_path, shallow=False)
        return res
    except OSError:
        filecmp.clear_cache()
        res = filecmp.cmp(file_path, config_file_path, shallow=False)
        return res


def check_file_exists(file_path: str | None = None) -> bool:
    if file_path is None:
        file_path = CONFIG_LOG_FILE_PATH

    path_parent = Path(file_path).parent
    path = path_parent / CONFIG_LOG_FILE_PATH
    exists = path.exists()
    if not exists:
        print(f"The path does not exist: {path}", file=sys.stderr)
    return exists


def write_json(data: MappingValue, file_path: str | None = None) -> None:
    data.update({"version": 1})
    if file_path is None:
        file_path = CONFIG_LOG_FILE_PATH
    parent_path = Path(file_path)
    new_path = parent_path / CONFIG_LOG_FILE_PATH
    try:
        with open(new_path, "w") as json_file:
            json.dump(data, json_file, indent=4)
    except TypeError as exc:
        raise TypeError(f"Data could not be serialized to JSON: {exc}") from exc
    except OSError as exc:
        raise OSError(f"Could not write JSON file at {file_path}: {exc}") from exc
    else:
        print("Successfully wrote file", file=sys.stderr)


def check_compatibility(
    new_file_path: str,
    curr_file_path: str | None = None,
    *,
    order_matters: bool = False,
) -> None:
    """ ""
    Check compatiblity for two files given the file paths
    1) Keys must be same as previous keys, and order_matters can determine if the order also matters
    2) Values must have the same types as previously
    3) Adding new entries is allowed
    4) Deleting entries is not allowed
    """
    # the lock file
    current_file_path = None
    if curr_file_path is None:
        current_file_path = Path(CONFIG_LOG_FILE_PATH)
    else:
        parent_new = Path(new_file_path).parent
        current_file_path = parent_new / "config.lock.json"
    context = ValidationContext(
        new_path=new_file_path,
        current_path=current_file_path,
        order_matters=order_matters,
    )
    new_data = FileReaderFactory.load(new_file_path)

    try:
        current_data = FileReaderFactory.load(current_file_path)
    except FileNotFoundError:
        raise ConfigLockError("lock file was not found, please use init")

    if order_matters:
        walk_yaml_in_order(current_data, new_data, context)
    else:
        walk_yaml_with_no_order(current_data, new_data, context)
