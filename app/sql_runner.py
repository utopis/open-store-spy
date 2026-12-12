"""Simple dbt-style SQL model runner executing ./models/*.sql in sorted order."""

from __future__ import annotations

from pathlib import Path

from app.db import Database, get_models_dir


def run_sql_models(db: Database, models_dir: Path | None = None) -> list[str]:
    """Execute every .sql model in models_dir in lexicographical order."""
    directory = models_dir or get_models_dir()
    if not directory.exists():
        return []

    executed: list[str] = []
    for sql_file in sorted(directory.glob("*.sql")):
        sql_text = sql_file.read_text(encoding="utf-8").strip()
        if not sql_text:
            continue
        db.execute(sql_text)
        executed.append(sql_file.name)
    return executed
