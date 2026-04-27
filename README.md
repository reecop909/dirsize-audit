# dirsize-audit

Print the total size of each immediate child directory under a path. Each scan is written to a local SQLite file unless `--no-store` is used.

```sh
python dirsize.py . --human
```

Use `--db path/to/history.sqlite3` to choose the database file. Sizes are printed as tab-separated name and value. Symlinked directories are not followed.

Run the tests with:

```sh
python -m unittest discover -s tests
```
