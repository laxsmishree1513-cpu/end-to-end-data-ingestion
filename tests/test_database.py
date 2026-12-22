import os
import pytest
from sqlalchemy import CheckConstraint, Column, Integer, MetaData, String, Table, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from database import _new_hashes_to_insert, load_rows, load_tables
from backend.database import metadata_engine

def test_metadata_sqlite_enforces_foreign_keys():
    with metadata_engine.connect() as conn:
        assert conn.execute(text("PRAGMA foreign_keys")).scalar_one() == 1

def test_new_hash_count_does_not_depend_on_mysql_affected_rowcount():
    # MySQL can report 2 affected rows for an ON DUPLICATE KEY UPDATE.
    # The loader's metric instead counts distinct keys absent before insertion.
    assert _new_hashes_to_insert(["new", "already", "new"], {"already"}) == {"new"}

def test_schema_mismatch_is_rejected_without_modifying_existing_table():
    url = os.environ["ETL_SQLITE_URL"]
    load_rows(url, "schema_demo", ["value"], [{"value": "first"}])
    with pytest.raises(ValueError, match="schema mismatch"):
        load_rows(url, "schema_demo", ["other"], [{"other": "second"}])
    engine = create_engine(url)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM schema_demo")).scalar_one() == 1
    engine.dispose()

def test_schema_preflight_does_not_create_other_tables_before_mismatch():
    url = os.environ["ETL_SQLITE_URL"]
    load_rows(url, "preflight_bad", ["value"], [{"value": "first"}])
    with pytest.raises(ValueError, match="schema mismatch"):
        load_tables(url, {
            "preflight_new": (["value"], [{"value": "would otherwise create"}]),
            "preflight_bad": (["other"], [{"other": "schema mismatch"}]),
        })
    engine = create_engine(url)
    with engine.connect() as conn:
        assert not inspect(engine).has_table("preflight_new")
        assert conn.execute(text("SELECT COUNT(*) FROM preflight_bad")).scalar_one() == 1
    engine.dispose()

def test_incompatible_destination_data_type_is_rejected():
    url = os.environ["ETL_SQLITE_URL"]
    load_rows(url, "typed_demo", ["amount"], [{"amount": "10"}])
    with pytest.raises(ValueError, match="data type mismatch"):
        load_rows(url, "typed_demo", ["amount"], [{"amount": "not-a-number"}])
    engine = create_engine(url)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM typed_demo")).scalar_one() == 1
    engine.dispose()

def test_insert_transaction_rolls_back_on_constraint_failure():
    url = os.environ["ETL_SQLITE_URL"]
    engine = create_engine(url)
    metadata = MetaData()
    Table("rollback_demo", metadata, Column("_etl_hash", String(64), primary_key=True),
          Column("value", Integer, nullable=False), CheckConstraint("value > 0"))
    metadata.create_all(engine)
    engine.dispose()

def test_clean_and_rejected_tables_share_one_insert_transaction():
    url = os.environ["ETL_SQLITE_URL"]
    engine = create_engine(url)
    metadata = MetaData()
    Table("atomic_rejected", metadata, Column("_etl_hash", String(64), primary_key=True),
          Column("value", Integer, nullable=False), CheckConstraint("value > 0"))
    metadata.create_all(engine); engine.dispose()
    with pytest.raises(IntegrityError):
        load_tables(url, {
            "atomic_clean": (["value"], [{"value": "1"}]),
            "atomic_rejected": (["value"], [{"value": "-1"}]),
        })
    engine = create_engine(url)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM atomic_clean")).scalar_one() == 0
        assert conn.execute(text("SELECT COUNT(*) FROM atomic_rejected")).scalar_one() == 0
    engine.dispose()
    with pytest.raises(IntegrityError):
        load_rows(url, "rollback_demo", ["value"], [{"value": "1"}, {"value": "-1"}])
    engine = create_engine(url)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM rollback_demo")).scalar_one() == 0
    engine.dispose()
