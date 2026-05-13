'''Scan immediate child directory sizes and record them in SQLite.'''
from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path
from typing import Sequence

from store import init_db, record_scan

DEFAULT_DB = '.dirsize.sqlite3'
UNITS = ('B', 'KiB', 'MiB', 'GiB', 'TiB')


def child_directories(root: Path) -> list[Path]:
    try:
        children = [item for item in root.iterdir() if item.is_dir()]
    except OSError as exc:
        raise ValueError(f'cannot read {root}: {exc}') from exc
    return sorted(children, key=lambda item: item.name.lower())


def directory_size(path: Path) -> int:
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path, onerror=lambda _err: None):
        for filename in filenames:
            item = Path(dirpath) / filename
            try:
                if item.is_file():
                    total += item.stat().st_size
            except OSError:
                continue
    return total


def human_size(size: int) -> str:
    value = float(size)
    for unit in UNITS:
        if value < 1024 or unit == UNITS[-1]:
            if unit == 'B':
                return f'{int(value)} {unit}'
            return f'{value:.1f} {unit}'
        value /= 1024
    return f'{size} B'


def scan(root: Path) -> list[tuple[str, int]]:
    return [(child.name, directory_size(child)) for child in child_directories(root)]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='dirsize', description='Print sizes of immediate child directories.')
    parser.add_argument('root', nargs='?', default='.', help='directory to inspect')
    parser.add_argument('--human', action='store_true', help='show sizes in human readable units')
    parser.add_argument('--db', default=DEFAULT_DB, help='SQLite history file')
    parser.add_argument('--no-store', action='store_true', help='skip writing scan history')
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f'dirsize: not a directory: {root}', file=sys.stderr)
        return 2
    try:
        rows = scan(root)
    except ValueError as exc:
        print(f'dirsize: {exc}', file=sys.stderr)
        return 2
    if not args.no_store:
        try:
            with sqlite3.connect(args.db) as conn:
                init_db(conn)
                record_scan(conn, str(root.resolve()), rows)
        except sqlite3.Error as exc:
            print(f'dirsize: cannot write {args.db}: {exc}', file=sys.stderr)
            return 3
    for name, size in rows:
        shown = human_size(size) if args.human else str(size)
        print(f'{name}\t{shown}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
