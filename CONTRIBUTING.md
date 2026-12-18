# Contributing

Bug reports, feature requests, and pull requests are welcome on [GitHub](https://github.com/saemeon/mpltablelayers/issues).

## Development setup

```bash
git clone https://github.com/saemeon/mpltablelayers
cd mpltablelayers
uv sync --group dev
```

Pre-commit hooks are managed with [prek](https://github.com/saemeon/prek). They run automatically on `git commit` once you have run `uv run prek install`.

## Running tests

```bash
uv run pytest
```

## Building docs

```bash
uv run mkdocs serve
```
