"""SQLAlchemy metadata and ETL destination database helpers."""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from sqlalchemy import Column, Integer, MetaData, String, Table, Text, create_engine, event, inspect, text
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import Engine, URL

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(ROOT / "data")))
META_URL = os.getenv("META_DATABASE_URL", f"sqlite:///{(DATA_DIR / 'metadata.db').as_posix()}")


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        if ":memory:" not in url:
            Path(url.split("///", 1)[1]).parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(url, connect_args={"check_same_thread": False})
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(dbapi_connection: Any, _: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
        return engine
    if url.startswith("mysql"):
        return create_engine(url, pool_pre_ping=True, pool_recycle=1800, connect_args={"connect_timeout": 5})
    if url.startswith("postgresql"):
        return create_engine(url, pool_pre_ping=True, pool_recycle=1800, connect_args={"connect_timeout": 5})
    return create_engine(url, pool_pre_ping=True, pool_recycle=1800)


metadata_engine = make_engine(META_URL)

def custom_destination_url(
    kind: str,
    host: str,
    port: int,
    database: str,
    username: str,
    password: str
) -> str:

    drivers = {
        "mysql": "mysql+pymysql",
        "postgresql": "postgresql+psycopg"
    }

    if kind not in drivers:
        raise ValueError("Unsupported database type.")

    host = host.strip().lower()

    if host not in {"localhost", "127.0.0.1"}:
        raise ValueError("Only local database hosts are allowed.")

    if not 1 <= port <= 65535:
        raise ValueError("Invalid database port.")

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,63}", database):
        raise ValueError("Invalid database name.")

    if not username.strip() or not password:
        raise ValueError("Username and password are required.")

    url = URL.create(
        drivername=drivers[kind],
        username=username,
        password=password,
        host="127.0.0.1",
        port=port,
        database=database
    )

    return url.render_as_string(hide_password=False)

def destination_url(kind: str) -> str:
    kind = kind.lower()
    if kind == "sqlite":
        return os.getenv("ETL_SQLITE_URL", f"sqlite:///{(DATA_DIR / 'destinations.sqlite3').as_posix()}")
    if kind == "mysql":
        user, password = os.getenv("MYSQL_USER"), os.getenv("MYSQL_PASSWORD")
        host, port, db = os.getenv("MYSQL_HOST", "localhost"), os.getenv("MYSQL_PORT", "3306"), os.getenv("MYSQL_DATABASE")
        if not all((user, password, db)): raise ValueError("MySQL credentials are not configured.")
        from urllib.parse import quote_plus
        return f"mysql+pymysql://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{db}"
    if kind == "postgresql":
        user, password = os.getenv("POSTGRES_USER"), os.getenv("POSTGRES_PASSWORD")
        host, port, db = os.getenv("POSTGRES_HOST", "localhost"), os.getenv("POSTGRES_PORT", "5432"), os.getenv("POSTGRES_DATABASE")
        if not all((user, password, db)): raise ValueError("PostgreSQL credentials are not configured.")
        from urllib.parse import quote_plus
        return f"postgresql+psycopg://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{db}"
    raise ValueError("Unsupported database type.")


def safe_identifier(value: str, *, max_length: int = 50) -> str:
    normalized = re.sub(r"[^A-Za-z0-9_]+", "_", value.strip()).strip("_").lower()
    if not normalized or not re.match(r"^[a-z_]", normalized): normalized = f"t_{normalized}"
    if len(normalized) > max_length:
        suffix = hashlib.sha256(normalized.encode()).hexdigest()[:8]
        normalized = normalized[:max_length - 9] + "_" + suffix
    return normalized


def isolated_table(user_id: int | None, name: str) -> str:
    clean = safe_identifier(name)
    return safe_identifier(f"u{user_id}_{clean}") if user_id is not None else clean



def _prepare_table(engine: Engine, table_name: str, columns: list[str], rows: list[dict[str, Any]]) -> tuple[Table, list[dict[str, Any]]]:
    if not re.fullmatch(r"[a-z_][a-z0-9_]{0,49}", table_name):
        raise ValueError("Invalid destination table identifier.")

    inspector = inspect(engine)
    existing = inspector.get_columns(table_name) if inspector.has_table(table_name) else None
    expected = [safe_identifier(c) for c in columns]

    if len(set(expected)) != len(expected) or "_etl_hash" in expected:
        raise ValueError("CSV column names collide after SQL-safe normalization.")

    def is_integer_column(c: str) -> bool:
        if re.search(r"phone|postal|zipcode|(^|_)(zip|code|id)($|_)", c.casefold()):
            return False

        vals = [
            r.get(c, "")
            for r in rows
            if r.get(c, "") not in (None, "")
        ]

        return bool(vals) and all(
            re.fullmatch(r"[+-]?\d+", str(v)) for v in vals
        )

    integer_columns = {c for c in columns if is_integer_column(c)}

    if existing is None:
        metadata = MetaData()

        inferred = [
            Column(
                safe_identifier(c),
                Integer() if c in integer_columns else Text(),
                nullable=True
            )
            for c in columns
        ]

        Table(
            table_name,
            metadata,
            Column("_etl_hash", String(64), primary_key=True),
            *inferred
        )

        metadata.create_all(engine)

    else:
        actual = [
            c["name"] for c in existing
            if c["name"] != "_etl_hash"
        ]

        if actual != expected or not any(
            c["name"] == "_etl_hash" for c in existing
        ):
            raise ValueError(
                "Destination schema mismatch; existing table was not modified."
            )

        for column in existing:
            if column["name"] == "_etl_hash":
                continue

            source_name = columns[expected.index(column["name"])]

            values = [
                r.get(source_name, "")
                for r in rows
                if r.get(source_name, "") not in (None, "")
            ]

            actual_integer = isinstance(column["type"], Integer)

            if not values:
                if actual_integer:
                    integer_columns.add(source_name)
                continue

            expected_integer = source_name in integer_columns

            if expected_integer != actual_integer:
                raise ValueError(
                    "Destination data type mismatch; existing table was not modified."
                )

    target = Table(table_name, MetaData(), autoload_with=engine)

    payload = []

    for row in rows:
        clean = {
            safe_identifier(k): row.get(k)
            for k in columns
        }

        for c in columns:
            key = safe_identifier(c)

            if c in integer_columns:
                value = clean[key]

                # Convert missing numeric values to SQL NULL.
                if value is None or value == "":
                    clean[key] = None
                else:
                    clean[key] = int(value)

        clean["_etl_hash"] = hashlib.sha256(
            json.dumps(
                clean,
                sort_keys=True,
                ensure_ascii=False
            ).encode()
        ).hexdigest()

        payload.append(clean)

    return target, payload


def _insert_payload(engine: Engine, conn: Any, target: Table, payload: list[dict[str, Any]]) -> int:
    inserted = 0

    for offset in range(0, len(payload), 500):
        batch = payload[offset:offset + 500]
        dialect = engine.dialect.name

        stmt = {
            "sqlite": sqlite_insert,
            "postgresql": pg_insert,
            "mysql": mysql_insert
        }.get(dialect)

        if stmt:
            query = stmt(target).values(batch)

            if dialect in {"sqlite", "postgresql"}:
                query = query.on_conflict_do_nothing(
                    index_elements=["_etl_hash"]
                )

            elif dialect == "mysql":
                batch_hashes = list(
                    dict.fromkeys(item["_etl_hash"] for item in batch)
                )

                present = set()

                for hash_offset in range(0, len(batch_hashes), 500):
                    chunk = batch_hashes[hash_offset:hash_offset + 500]

                    present.update(
                        conn.execute(
                            target.select()
                            .with_only_columns(target.c._etl_hash)
                            .where(target.c._etl_hash.in_(chunk))
                        ).scalars()
                    )

                new_hashes = _new_hashes_to_insert(
                    batch_hashes, present
                )

                query = query.on_duplicate_key_update(
                    _etl_hash=query.inserted._etl_hash
                )

                conn.execute(query)
                inserted += len(new_hashes)
                continue

            if dialect == "postgresql":
                result = conn.execute(
                    query.returning(target.c._etl_hash)
                )
                inserted += len(result.scalars().all())

            else:
                result = conn.execute(query)
                inserted += result.rowcount if result.rowcount >= 0 else 0

        else:
            for item in batch:
                exists = conn.execute(
                    target.select().where(
                        target.c._etl_hash == item["_etl_hash"]
                    )
                ).first()

                if not exists:
                    conn.execute(target.insert().values(**item))
                    inserted += 1

    return inserted

def _new_hashes_to_insert(batch_hashes: list[str], existing_hashes: set[str]) -> set[str]:
    """Count unique batch keys missing from the destination, independent of driver rowcount."""
    return set(batch_hashes).difference(existing_hashes)


def load_tables(url: str, tables: dict[str, tuple[list[str], list[dict[str, Any]]]], *, on_schema_validated: Any = None) -> dict[str, dict[str, Any]]:
    """Prepare destination schemas then atomically insert all supplied tables."""
    engine = make_engine(url)
    try:
        inspector = inspect(engine)
        # Validate all existing destination schemas before creating any new
        # table, so a later mismatch cannot leave an unrelated empty table.
        ordered_names = sorted(tables, key=lambda name: (not inspector.has_table(name), name))
        prepared = {name: _prepare_table(engine, name, *tables[name]) for name in ordered_names}
        inserted: dict[str, int] = {}
        with engine.connect() as conn:
            locks = []
            with conn.begin():
                try:
                    if engine.dialect.name == "mysql":
                        for name in sorted(prepared):
                            lock_name = "etl:" + hashlib.sha256(name.encode()).hexdigest()[:60]
                            if conn.execute(text("SELECT GET_LOCK(:name, 30)"), {"name": lock_name}).scalar_one() != 1:
                                raise TimeoutError("Could not acquire destination table ingestion lock.")
                            locks.append(lock_name)
                    if on_schema_validated:
                        on_schema_validated()
                    for name, (target, payload) in prepared.items():
                        inserted[name] = _insert_payload(engine, conn, target, payload)
                finally:
                    if engine.dialect.name == "mysql":
                        for lock_name in reversed(locks):
                            conn.execute(text("SELECT RELEASE_LOCK(:name)"), {"name": lock_name})
        return {name: {"inserted_records": inserted[name], "existing_records_skipped": len(tables[name][1]) - inserted[name],
                       "table_name": name, "schema_validation": "passed"} for name in tables}
    finally:
        engine.dispose()


def load_rows(url: str, table_name: str, columns: list[str], rows: list[dict[str, Any]], *, on_schema_validated: Any = None) -> dict[str, Any]:
    """Create a table and insert normalized rows transactionally with row-hash idempotency."""
    return load_tables(url, {table_name: (columns, rows)}, on_schema_validated=on_schema_validated)[table_name]


def test_connection(
    kind: str,
    connection_url: str | None = None
) -> dict[str, str]:

    engine = make_engine(
        connection_url or destination_url(kind)
    )

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        return {
            "database": kind,
            "status": "connected"
        }

    finally:
        engine.dispose()
