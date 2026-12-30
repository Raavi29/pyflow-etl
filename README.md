# PyFlow

A small framework for data pipelines in Python: read rows from CSV or JSON, clean them, check them, and load them into SQLite or CSV.

```python
report = (Pipeline("sales")
          .extract(...)
          .transform(...)
          .validate(...)
          .load(...)
          .run())
```

`run_demo.py` has the full working version of this and prints the report.

## What it does

- **Extract:** reads CSV and JSON. Big CSV files are streamed one row at a time, so memory stays flat.
- **Transform:** casts types, drops rows with missing fields, removes duplicates and adds new columns. A bad cell becomes `None` and does not stop the run.
- **Validate:** splits rows into good and quarantined, so one bad record does not sink the batch.
- **Load:** writes to SQLite inside a transaction. If anything fails, nothing is written.
- **Report:** counts the rows at every stage.

There are also `@retry` and `@timed` decorators in `pyflow/utils.py`.

## Run it

```
python run_demo.py
pip install pytest && pytest tests      # 10 tests
```

The core uses only the standard library. `config/pipeline.yaml` shows how a pipeline could look as config. The framework does not read it yet.

## About this repo

This is a worked project based on a Tutedude course, and I am still studying it. It is coursework, not original research, and nothing here was submitted to the course.
