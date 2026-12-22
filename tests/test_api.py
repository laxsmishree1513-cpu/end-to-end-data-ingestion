from fastapi.testclient import TestClient
from backend.main import app
from database import DATA_DIR
from sqlalchemy import create_engine, text
import os

PASSWORD = "VerySecurePassword123!"

def new_client():
    c = TestClient(app)
    return c

def register_login(c, email):
    r = c.post("/api/auth/register", json={"full_name": "Sample User", "email": email, "password": PASSWORD})
    assert r.status_code == 201, r.text
    r = c.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    assert c.cookies.get("etl_access")
    assert c.cookies.get("etl_csrf")
    return r.json()["user"]

def csrf_headers(c):
    return {"X-CSRF-Token": c.cookies.get("etl_csrf")}

def test_registration_duplicate_login_and_cookie_security():
    with new_client() as c:
        user = register_login(c, "first@example.com")
        assert user["email"] == "first@example.com"
        access_cookie = next(cookie for cookie in c.cookies.jar if cookie.name == "etl_access")
        assert access_cookie.has_nonstandard_attr("HttpOnly")
        duplicate = c.post("/api/auth/register", json={"full_name": "Other User", "email": "FIRST@example.com", "password": PASSWORD})
        assert duplicate.status_code == 409
        assert c.post("/api/auth/login", json={"email": "first@example.com", "password": "wrong"}).status_code == 401

def test_password_minimum_and_unauthenticated_protection():
    with new_client() as c:
        short = c.post("/api/auth/register", json={"full_name": "Sample User", "email": "short@example.com", "password": "x" * 14})
        assert short.status_code == 422
        minimum = c.post("/api/auth/register", json={"full_name": "Sample User", "email": "minimum@example.com", "password": "x" * 15})
        assert minimum.status_code == 201
        assert c.get("/api/dashboard").status_code == 401
        assert c.get("/api/history").status_code == 401

def test_invalid_token_and_logout():
    with new_client() as c:
        c.cookies.set("etl_access", "not-a-valid-jwt")
        assert c.get("/api/auth/me").status_code == 401
        c.cookies.clear()
        register_login(c, "logout@example.com")
        response = c.post("/api/auth/logout", headers=csrf_headers(c))
        assert response.status_code == 200
        assert c.get("/api/auth/me").status_code == 401

def test_pipeline_repeat_results_download_and_user_isolation():
    content = ("id,email,amount,joining_date\n"
               "001,alice@example.com,10,2024-01-01\n"
               "001,alice@example.com,10,2024-01-01\n"
               "002,bob@example.com,bad,31/31/2024\n"
               "003,carol@example.com,12,2024-02-01\n").encode()
    with new_client() as alice, new_client() as bob:
        register_login(alice, "alice@example.com")
        register_login(bob, "bob@example.com")
        first = alice.post("/api/etl/run", files={"file": ("staff.csv", content, "text/csv")}, data={"database": "sqlite"}, headers=csrf_headers(alice))
        assert first.status_code == 201, first.text
        result = first.json()
        assert result["total_records"] == 4
        assert result["duplicates_removed"] == 1
        assert result["rejected_records"] == 1
        assert result["inserted_records"] == 2
        assert result["execution_status"] == "success"
        assert result["rejection_reasons"]["Invalid numeric value in amount"] == 1
        second = alice.post("/api/etl/run", files={"file": ("staff.csv", content, "text/csv")}, data={"database": "sqlite"}, headers=csrf_headers(alice))
        assert second.status_code == 201, second.text
        assert second.json()["inserted_records"] == 0
        assert second.json()["existing_records_skipped"] == 2
        run_id = result["execution_id"]
        assert alice.get(f"/api/results/{run_id}").status_code == 200
        assert alice.get(f"/api/download/{run_id}/cleaned").status_code == 200
        report_download = alice.get(f"/api/download/{run_id}/report")
        assert report_download.status_code == 200
        assert report_download.json()["profile"]["total_records"] == 4
        assert bob.get(f"/api/results/{run_id}").status_code == 404
        assert bob.get(f"/api/download/{run_id}/cleaned").status_code == 404
        assert len(alice.get("/api/history").json()["items"]) == 2
        dashboard = alice.get("/api/dashboard").json()
        assert dashboard["total_records"] == 8
        assert dashboard["inserted_records"] == 2
        assert dashboard["rejected_records"] == 2

def test_upload_validation_csrf_and_database_unavailable(monkeypatch):
    with new_client() as c:
        register_login(c, "validation@example.com")
        no_csrf = c.post("/api/preview", files={"file": ("x.csv", b"a\nb\n", "text/csv")})
        assert no_csrf.status_code == 403
        wrong_type = c.post("/api/preview", files={"file": ("x.txt", b"a\nb\n", "text/plain")}, headers=csrf_headers(c))
        assert wrong_type.status_code == 400
        empty = c.post("/api/preview", files={"file": ("empty.csv", b"", "text/csv")}, headers=csrf_headers(c))
        assert empty.status_code == 400
        monkeypatch.setenv("ETL_REQUIRED_COLUMNS", "employee_id")
        missing = c.post("/api/preview", files={"file": ("missing.csv", b"name,amount\nAda,3\n", "text/csv")}, headers=csrf_headers(c))
        assert missing.status_code == 400
        monkeypatch.setenv("MYSQL_USER", "test")
        monkeypatch.setenv("MYSQL_PASSWORD", "test")
        monkeypatch.setenv("MYSQL_DATABASE", "test")
        monkeypatch.setenv("MYSQL_HOST", "127.0.0.1")
        monkeypatch.setenv("MYSQL_PORT", "1")
        conn = c.post("/api/databases/test", json={"database": "mysql"}, headers=csrf_headers(c))
        assert conn.status_code == 200
        assert conn.json()["status"] == "unavailable"

def test_failed_schema_load_keeps_profile_and_validation_statistics():
    with new_client() as c:
        register_login(c, "schema-failure@example.com")
        first = c.post("/api/etl/run", files={"file": ("same.csv", b"id,value\n1,one\n", "text/csv")},
                       data={"database": "sqlite", "table_name": "stage_report"}, headers=csrf_headers(c))
        assert first.status_code == 201
        failed = c.post("/api/etl/run", files={"file": ("same.csv", b"id,other\n2,two\n", "text/csv")},
                        data={"database": "sqlite", "table_name": "stage_report"}, headers=csrf_headers(c))
        body = failed.json()
        assert body["execution_status"] == "failed"
        assert body["total_records"] == 1
        assert body["valid_records"] == 1
        assert body["profile"]["total_records"] == 1
        assert body["stages"]["extraction"] == "passed"
        assert body["stages"]["profiling"] == "passed"
        assert body["stages"]["validation"] == "passed"
        assert body["stages"]["schema_validation"] == "failed"
        assert body["stages"]["database_loading"] == "not_started"

def test_delete_execution_requires_csrf_and_owner_and_removes_private_files():
    content = b"id,value\n1,one\n"
    with new_client() as alice, new_client() as bob:
        alice_user = register_login(alice, "delete-owner@example.com")
        register_login(bob, "delete-other@example.com")
        created = alice.post("/api/etl/run", files={"file": ("delete-me.csv", content, "text/csv")},
                             data={"database": "sqlite"}, headers=csrf_headers(alice))
        assert created.status_code == 201
        run_id = created.json()["execution_id"]
        run_dir = DATA_DIR / "users" / str(alice_user["id"]) / run_id
        assert run_dir.is_dir()
        assert alice.delete(f"/api/history/{run_id}").status_code == 403
        assert bob.delete(f"/api/history/{run_id}", headers=csrf_headers(bob)).status_code == 404
        deleted = alice.delete(f"/api/history/{run_id}", headers=csrf_headers(alice))
        assert deleted.status_code == 204
        assert not run_dir.exists()
        assert alice.get(f"/api/results/{run_id}").status_code == 404
        assert all(item["id"] != run_id for item in alice.get("/api/history").json()["items"])
        engine = create_engine(os.environ["ETL_SQLITE_URL"])
        with engine.connect() as conn:
            assert conn.execute(text(f"SELECT COUNT(*) FROM {created.json()['table_name']}")).scalar_one() == 1
        engine.dispose()
