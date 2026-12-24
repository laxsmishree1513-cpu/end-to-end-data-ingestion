from __future__ import annotations
import json, logging, os, secrets, shutil
from contextlib import asynccontextmanager
from datetime import timezone
from pathlib import Path
from typing import Annotated
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator, SecretStr
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("etl_studio")

from etl_core import MAX_FILE_BYTES, ETLError, process_csv
from database import DATA_DIR, test_connection, custom_destination_url
from .database import SessionLocal, init_db
from .models import EtlRun, User
from .security import (clear_login_failures, create_token, decode_token, hash_password,
                       rate_limited, record_login_failure, verify_password, verify_unknown_user, csrf_valid)
from .etl_service import execute_pipeline

@asynccontextmanager
async def lifespan(_: FastAPI):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    init_db()
    if not os.getenv("JWT_SECRET"):
        logger.warning("JWT_SECRET is unset; sessions will not survive a server restart. Configure .env for stable local sessions.")
    yield

app = FastAPI(title="ETL Studio API", version="1.0.0", lifespan=lifespan)
origins = [x.strip() for x in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["GET", "POST", "DELETE", "OPTIONS"], allow_headers=["Content-Type", "X-CSRF-Token"])

class RegisterPayload(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=15, max_length=256)
    @field_validator("full_name")
    @classmethod
    def trim_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2: raise ValueError("Full name must contain at least two characters.")
        return v
    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        v = v.strip().casefold()
        if "@" not in v or "." not in v.rsplit("@", 1)[-1]: raise ValueError("Enter a valid email address.")
        return v

class LoginPayload(BaseModel):
    email: str
    password: str

class DatabaseCredentials(BaseModel):
    host: str = "127.0.0.1"
    port: int = Field(ge=1, le=65535)
    database: str
    username: str
    password: SecretStr


class TestDatabasePayload(BaseModel):
    database: str
    credentials: DatabaseCredentials | None = None

def user_dict(user: User) -> dict:
    created = user.created_at
    if created.tzinfo is None: created = created.replace(tzinfo=timezone.utc)
    return {"id": user.id, "full_name": user.full_name, "email": user.email, "created_at": created.isoformat()}

def get_current_user(request: Request) -> User:
    token = request.cookies.get("etl_access")
    if not token: raise HTTPException(401, "Authentication required.")
    try: uid = decode_token(token)
    except Exception: raise HTTPException(401, "Session expired or invalid. Please sign in again.")
    with SessionLocal() as session:
        user = session.get(User, uid)
        if not user or not user.is_active: raise HTTPException(401, "Session expired or invalid. Please sign in again.")
        session.expunge(user)
        return user

CurrentUser = Annotated[User, Depends(get_current_user)]

def require_csrf(request: Request) -> None:
    if not csrf_valid(request.cookies.get("etl_csrf"), request.headers.get("X-CSRF-Token")):
        raise HTTPException(403, "CSRF validation failed. Refresh the page and try again.")
    if request.headers.get("origin") and request.headers["origin"] not in origins:
        raise HTTPException(403, "Request origin is not allowed.")

def set_auth_cookies(response: Response, token: str) -> None:
    secure = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    response.set_cookie("etl_access", token, httponly=True, secure=secure, samesite="lax", max_age=45 * 60, path="/")
    response.set_cookie("etl_csrf", secrets.token_urlsafe(32), httponly=False, secure=secure, samesite="lax", max_age=45 * 60, path="/")

@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "etl-studio-api"}

@app.post("/api/auth/register", status_code=201)
def register(payload: RegisterPayload) -> dict:
    with SessionLocal() as session:
        user = User(full_name=payload.full_name, email=payload.email, password_hash=hash_password(payload.password))
        session.add(user)
        try: session.commit(); session.refresh(user)
        except IntegrityError:
            session.rollback(); raise HTTPException(409, "An account with this email already exists.")
        return {"user": user_dict(user), "message": "Account created. Please sign in."}

@app.post("/api/auth/login")
def login(payload: LoginPayload, request: Request, response: Response) -> dict:
    key = request.client.host if request.client else "unknown"
    if rate_limited(key): raise HTTPException(429, "Too many sign-in attempts. Try again in 10 minutes.")
    email = payload.email.strip().casefold()
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            verify_unknown_user(payload.password)
            valid = False
        else:
            valid = verify_password(payload.password, user.password_hash)
        if not valid or not user.is_active:
            record_login_failure(key); raise HTTPException(401, "Invalid email or password.")
        clear_login_failures(key)
        set_auth_cookies(response, create_token(user.id))
        return {"user": user_dict(user)}

@app.get("/api/auth/me")
def me(user: CurrentUser) -> dict:
    return {"user": user_dict(user)}

@app.post("/api/auth/logout")
def logout(response: Response, user: CurrentUser, _: Annotated[None, Depends(require_csrf)]) -> dict:
    response.delete_cookie("etl_access", path="/"); response.delete_cookie("etl_csrf", path="/")
    return {"message": "Signed out."}

@app.get("/api/databases")
def databases(_: CurrentUser) -> dict:
    return {"databases": [{"id": "sqlite", "name": "SQLite", "configured": True},
                          {"id": "mysql", "name": "MySQL", "configured": all(os.getenv(k) for k in ("MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DATABASE"))},
                          {"id": "postgresql", "name": "PostgreSQL", "configured": all(os.getenv(k) for k in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DATABASE"))}]}

@app.post("/api/databases/test")
def database_test(
    payload: TestDatabasePayload,
    _: CurrentUser,
    __: Annotated[None, Depends(require_csrf)]
) -> dict:

    if payload.database not in {"sqlite", "mysql", "postgresql"}:
        raise HTTPException(400, "Unsupported database type.")

    try:
        connection_url = None

        if payload.credentials is not None:
            c = payload.credentials

            connection_url = custom_destination_url(
                kind=payload.database,
                host=c.host,
                port=c.port,
                database=c.database,
                username=c.username,
                password=c.password.get_secret_value()
            )

        return test_connection(
            payload.database,
            connection_url
        )

    except Exception as exc:
        logger.info(
            "Connection test failed for %s: %s",
            payload.database,
            type(exc).__name__
        )

        return {
            "database": payload.database,
            "status": "unavailable",
            "message": "Connection failed. Check database credentials and configuration."
        }
async def read_upload(file: UploadFile) -> tuple[str, bytes]:
    name = Path(file.filename or "upload.csv").name
    if Path(name).suffix.casefold() != ".csv": raise HTTPException(400, "Only CSV files are supported.")
    content = await file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES: raise HTTPException(413, "CSV exceeds the 25 MB upload limit.")
    if not content: raise HTTPException(400, "CSV file is empty.")
    return name, content

@app.post("/api/preview")
async def preview(file: UploadFile = File(...), user: CurrentUser = None, _: Annotated[None, Depends(require_csrf)] = None) -> dict:
    name, content = await read_upload(file)
    user_dir = DATA_DIR / "users" / str(user.id) / "previews"; user_dir.mkdir(parents=True, exist_ok=True)
    path = user_dir / f"{secrets.token_hex(16)}.csv"
    try:
        path.write_bytes(content)
        required = [x.strip() for x in os.getenv("ETL_REQUIRED_COLUMNS", "").split(",") if x.strip()]
        result = process_csv(path, required_columns=required)
        return {"filename": name, "profile": result["profile"], "preview": result["records"][:50],
                "columns": result["columns"], "quality_issues": result["profile"]["quality_issues"]}
    except ETLError as exc: raise HTTPException(400, str(exc))
    finally: path.unlink(missing_ok=True)

@app.post("/api/etl/run", status_code=201)
async def run_etl(file: UploadFile = File(...), database: str = Form("sqlite"), table_name: str | None = Form(None), credentials: str | None = Form(None), user: CurrentUser = None, _: Annotated[None, Depends(require_csrf)] = None) -> dict:
    if database not in {"sqlite", "mysql", "postgresql"}: raise HTTPException(400, "Unsupported database type.")
    if table_name is not None and (len(table_name) > 50 or not table_name.strip()): raise HTTPException(422, "Table name must contain 1–50 characters.")
    name, content = await read_upload(file)
    connection_url = None

    if credentials is not None:
        try:
            c = DatabaseCredentials.model_validate_json(credentials)
            connection_url = custom_destination_url(database, c.host, c.port, c.database, c.username, c.password.get_secret_value())
        except ValueError:
            raise HTTPException(400, "Invalid database credentials or connection settings.") from None

    result = execute_pipeline(user.id, name, content, database, table_name, connection_url)
    return result

@app.get("/api/history")
def history(user: CurrentUser, limit: int = 100, q: str = "", status: str = "") -> dict:
    limit = max(1, min(limit, 200))
    with SessionLocal() as session:
        query = select(EtlRun).where(EtlRun.user_id == user.id).order_by(EtlRun.created_at.desc()).limit(limit)
        rows = session.scalars(query).all()
        items = [history_item(r) for r in rows if (not q or q.casefold() in r.filename.casefold()) and (not status or r.status == status)]
        return {"items": items}

@app.delete("/api/history/{run_id}", status_code=204)
def delete_history_run(run_id: str, user: CurrentUser, _: Annotated[None, Depends(require_csrf)]) -> Response:
    with SessionLocal() as session:
        row = session.scalar(select(EtlRun).where(EtlRun.id == run_id, EtlRun.user_id == user.id))
        if row is None:
            raise HTTPException(404, "Execution not found.")
        session.delete(row)
        session.commit()

    user_dir = (DATA_DIR / "users" / str(user.id)).resolve()
    run_dir = (user_dir / run_id).resolve()
    if run_dir.parent != user_dir:
        logger.warning("Skipped unsafe execution cleanup for run %s and user %s", run_id, user.id)
        return Response(status_code=204)
    try:
        shutil.rmtree(run_dir, ignore_errors=False)
    except FileNotFoundError:
        pass
    except OSError:
        # Metadata deletion is authoritative; an orphaned private file must not
        # turn a successfully deleted history item into a misleading failure.
        logger.exception("Could not remove private files for deleted run %s and user %s", run_id, user.id)
    return Response(status_code=204)

def history_item(r: EtlRun) -> dict:
    return {"id": r.id, "filename": r.filename, "database_type": r.database_type, "table_name": r.table_name,
            "total_records": r.total_records, "valid_records": r.valid_records, "rejected_records": r.rejected_records,
            "inserted_records": r.inserted_records, "duplicate_records": r.duplicate_records,
            "execution_time": r.execution_time, "status": r.status, "created_at": r.created_at.isoformat()}

@app.get("/api/results/{run_id}")
def results(run_id: str, user: CurrentUser) -> dict:
    with SessionLocal() as session:
        row = session.scalar(select(EtlRun).where(EtlRun.id == run_id, EtlRun.user_id == user.id))
        if not row: raise HTTPException(404, "Execution not found.")
        return json.loads(row.result_json)

def output_file(run_id: str, kind: str, user: User) -> Path:
    if kind not in {"cleaned", "rejected", "report"}: raise HTTPException(400, "Invalid output type.")
    with SessionLocal() as session:
        row = session.scalar(select(EtlRun).where(EtlRun.id == run_id, EtlRun.user_id == user.id))
        if not row: raise HTTPException(404, "Execution not found.")
    path = (DATA_DIR / "users" / str(user.id) / run_id / {"cleaned": "cleaned.csv", "rejected": "rejected.csv", "report": "report.json"}[kind]).resolve()
    expected = (DATA_DIR / "users" / str(user.id) / run_id).resolve()
    if expected not in path.parents or not path.is_file(): raise HTTPException(404, "Output file not found.")
    return path

@app.get("/api/preview/{run_id}/{kind}")
def preview_run(run_id: str, kind: str, user: CurrentUser) -> dict:
    if kind not in {"cleaned", "rejected"}: raise HTTPException(400, "Invalid preview type.")
    data = results(run_id, user)
    key = "cleaned_preview" if kind == "cleaned" else "rejected_preview"
    return {"items": data.get(key, [])}

@app.get("/api/download/{run_id}/{kind}")
def download(run_id: str, kind: str, user: CurrentUser):
    path = output_file(run_id, kind, user)
    return FileResponse(path, filename=f"{run_id}-{kind}.{ 'json' if kind == 'report' else 'csv'}", media_type="application/json" if kind == "report" else "text/csv")

@app.get("/api/dashboard")
def dashboard(user: CurrentUser) -> dict:
    with SessionLocal() as session:
        rows = session.scalars(select(EtlRun).where(EtlRun.user_id == user.id)).all()
    total = sum(x.total_records for x in rows); valid = sum(x.valid_records for x in rows)
    rejected = sum(x.rejected_records for x in rows); inserted = sum(x.inserted_records for x in rows)
    duplicates = sum(x.duplicate_records for x in rows)
    return {"total_records": total, "valid_records": valid, "rejected_records": rejected,
            "duplicate_records": duplicates, "inserted_records": inserted, "total_executions": len(rows),
            "successful_executions": sum(x.status == "success" for x in rows),
            "failed_executions": sum(x.status == "failed" for x in rows),
            "data_quality_percent": round(100 * valid / total, 1) if total else 0,
            "average_duration": round(sum(x.execution_time for x in rows) / len(rows), 3) if rows else 0,
            "recent": [history_item(x) for x in sorted(rows, key=lambda x: x.created_at, reverse=True)[:8]],
            "backend_status": "connected"}
