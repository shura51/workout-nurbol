"""Тонкий слой доступа к БД: PostgreSQL (psycopg) в проде, SQLite в тестах.

В SQL используются плейсхолдеры '?', для PostgreSQL они заменяются на '%s'.
"""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class DB:
    def __init__(self, url: str):
        self.url = url
        self.is_pg = url.startswith(("postgres://", "postgresql://"))
        if self.is_pg:
            import psycopg
            from psycopg.rows import dict_row
            self.conn = psycopg.connect(url, row_factory=dict_row, autocommit=True)
        else:
            path = url.replace("sqlite:///", "", 1)
            self.conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
            self.conn.row_factory = sqlite3.Row

    def execute(self, sql: str, params=()):
        if self.is_pg:
            sql = sql.replace("?", "%s")
        cur = self.conn.execute(sql, params)
        return cur

    def one(self, sql, params=()):
        row = self.execute(sql, params).fetchone()
        return dict(row) if row else None

    def all(self, sql, params=()):
        return [dict(r) for r in self.execute(sql, params).fetchall()]

    def close(self):
        self.conn.close()


def migrate(db: DB) -> list[str]:
    """Применяет SQL-миграции по порядку; уже применённые пропускает."""
    db.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)")
    folder = ROOT / "migrations" / ("postgres" if db.is_pg else "sqlite")
    applied = {r["name"] for r in db.all("SELECT name FROM schema_migrations")}
    done = []
    for f in sorted(folder.glob("*.sql")):
        if f.name in applied:
            continue
        db.execute(f.read_text(encoding="utf-8"))
        db.execute("INSERT INTO schema_migrations (name) VALUES (?)", (f.name,))
        done.append(f.name)
    return done
