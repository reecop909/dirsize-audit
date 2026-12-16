from __future__ import annotations

import io
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import dirsize
import store


class ScannerTest(unittest.TestCase):
    def test_child_directories_sorted_case_insensitive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'Beta').mkdir()
            (root / 'alpha').mkdir()
            (root / 'file.txt').write_text('x', encoding='utf-8')
            names = [item.name for item in dirsize.child_directories(root)]
            self.assertEqual(names, ['alpha', 'Beta'])

    def test_directory_size_counts_nested_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nested = root / 'a' / 'b'
            nested.mkdir(parents=True)
            (root / 'a' / 'one.txt').write_text('1234', encoding='utf-8')
            (nested / 'two.txt').write_text('123456', encoding='utf-8')
            self.assertEqual(dirsize.directory_size(root / 'a'), 10)

    def test_human_size_units(self) -> None:
        self.assertEqual(dirsize.human_size(0), '0 B')
        self.assertEqual(dirsize.human_size(1024), '1.0 KiB')
        self.assertEqual(dirsize.human_size(1536), '1.5 KiB')

    def test_scan_returns_child_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'logs').mkdir()
            (root / 'logs' / 'app.log').write_text('abc', encoding='utf-8')
            self.assertEqual(dirsize.scan(root), [('logs', 3)])


class CliTest(unittest.TestCase):
    def test_main_prints_human_sizes_without_store(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data').mkdir()
            (root / 'data' / 'file.bin').write_bytes(b'x' * 2048)
            out = io.StringIO()
            with redirect_stdout(out):
                code = dirsize.main([str(root), '--human', '--no-store'])
            self.assertEqual(code, 0)
            self.assertIn('data\t2.0 KiB', out.getvalue())

    def test_missing_root_returns_two(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / 'missing'
            with redirect_stderr(io.StringIO()):
                code = dirsize.main([str(missing), '--no-store'])
            self.assertEqual(code, 2)

    def test_main_writes_scan_to_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'root'
            root.mkdir()
            (root / 'cache').mkdir()
            (root / 'cache' / 'blob.bin').write_bytes(b'x' * 4)
            db_path = Path(tmp) / 'history.sqlite3'
            out = io.StringIO()
            with redirect_stdout(out):
                code = dirsize.main([str(root), '--db', str(db_path)])
            self.assertEqual(code, 0)
            with sqlite3.connect(db_path) as conn:
                self.assertEqual(store.latest_scan(conn), [('cache', 4)])


class StoreTest(unittest.TestCase):
    def test_record_and_latest_scan(self) -> None:
        conn = sqlite3.connect(':memory:')
        store.init_db(conn)
        scan_id = store.record_scan(conn, '/tmp/project', [('a', 12), ('b', 7)])
        self.assertEqual(scan_id, 1)
        self.assertEqual(store.latest_scan(conn), [('a', 12), ('b', 7)])
        self.assertEqual(store.latest_scan(conn, '/tmp/other'), [])
