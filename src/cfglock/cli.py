import argparse
from pathlib import Path
import sys

from cfglock.validator import ConfigLockError

from .helper import (
    FileReaderFactory,
    check_compatibility,
    check_file_exists,
    check_file_identicality,
    write_json,
)


def init(
    args,
) -> None:
    """
    Reads a YAML config and generates a lockfile.
    """
    if check_file_exists(args.file_path):
        print("File already exists!", file=sys.stderr)
    else:
        data = FileReaderFactory.load(args.file_path)
        parent = Path(args.file_path).parent
        write_json(data, parent)


def sync(args) -> None:
    """
    Used to check if lock file and proposed file are out of sync
    """
    if check_file_identicality(args.file_path):
        print("The file has not changed.", file=sys.stderr)
    else:
        raise ConfigLockError(
            "The lock file is outdated, run lock to update the lock file!", error_code=1
        )


def lock(
    args,
) -> None:
    """
    Used to update the lock file, IF compatible
    """
    if check_file_exists(args.file_path):
        check_compatibility(args.file_path, order_matters=args.order_matters)
        data = FileReaderFactory.load(args.file_path)
        parent = Path(args.file_path).parent
        write_json(data, parent)
    else:
        print(
            "File does not exist, please create a lock file using init first.",
            file=sys.stderr,
        )
        raise ConfigLockError("lock file was not found, please create it first")


def main():
    parser = argparse.ArgumentParser(
        prog="cfglock", description="Secure GitOps YAML validation engine."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # init
    init_parser = subparsers.add_parsers("init", help="init a file")
    init_parser.add_argument("file_path", help="the path for the newly proposed file")
    init_parser.set_defaults(func=init)

    # lock
    lock_parser = subparsers.add_parsers("lock", help="lock a file")
    lock_parser.add_argument("file_path", help="the path for the newly proposed file")
    lock_parser.add_argument(
        "--order_matters",
        help="if the orders of the keys matter or not",
        action="store_true",
    )
    lock_parser.set_defaults(func=lock)

    # sync
    sync_parser = subparsers.add_parsers("sync", help="Sync a file")
    sync_parser.add_argument("file_path", help="the path for the newly proposed file")
    sync_parser.set_defaults(func=sync)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
