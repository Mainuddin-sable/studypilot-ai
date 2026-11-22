"""FastAPI application exposing StudyPilot's existing learning services."""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import re
import secrets
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path, PurePosixPath
from typing import Annotated, Any

from fastapi import Cookie, Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
import pymupdf

from backend.auth_store import (
    SESSION_TTL_SECONDS,
    create_session,
    create_user,
    delete_session,
    find_user_by_email,
    get_quiz,
    get_session_key,
    get_user_for_session,
    initialize_auth_store,
    clear_login_attempts,
    login_block_seconds,
    record_failed_login,
    save_quiz,
    save_quiz_result,
)
from backend.config import APP_ENV, MAX_UPLOAD_SIZE_MB
from backend.database.vector_store import get_collection
from backend.generation.answer_generator import answer_question
from backend.generation.quiz_service import create_quiz, submit_quiz
from backend.ingestion.pipeline import ingest_pdf


logger = logging.getLogger("studypilot.api")
API_PREFIX = "/api/v1"
SESSION_COOKIE = "studypilot_session"
MAX_UPLOAD_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
PASSWORD_ITERATIONS = 310_000
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "STUDYPILOT_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(StrictModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=10, max_length=128)


class QuestionRequest(StrictModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    n_results: int = Field(default=3, ge=1, le=10)


class QuizRequest(StrictModel):
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    num_questions: int = Field(default=5, ge=1, le=10)


class QuizSubmission(StrictModel):
    answers: dict[str, str]


def _public_error(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": {"code": code, "message": message}})


def _hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return derived.hex(), salt.hex()


def _password_matches(password: str, expected_hash: str, salt_hex: str) -> bool:
    actual_hash, _ = _hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(actual_hash, expected_hash)


def _make_session_cookie(raw_session: str) -> str:
    signature = hmac.new(get_session_key(), raw_session.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{raw_session}.{signature}"


def _read_session_cookie(cookie: str | None) -> str | None:
    if not cookie or "." not in cookie:
        return None
    raw_session, supplied_signature = cookie.rsplit(".", 1)
    expected = hmac.new(get_session_key(), raw_session.encode("utf-8"), hashlib.sha256).hexdigest()
    return raw_session if hmac.compare_digest(expected, supplied_signature) else None


def _set_session_cookie(response: Response, raw_session: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=_make_session_cookie(raw_session),
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=APP_ENV != "development",
        samesite="lax",
        path="/",
    )


def _normalize_email(email: str) -> str:
    normalized = email.strip().lower()
    if not EMAIL_PATTERN.fullmatch(normalized):
        raise HTTPException(status_code=422, detail={"code": "invalid_email", "message": "Enter a valid email address."})
    return normalized


def get_current_user(
    studypilot_session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> dict[str, str]:
    raw_session = _read_session_cookie(studypilot_session)
    user = get_user_for_session(raw_session) if raw_session else None
    if not user:
        raise HTTPException(status_code=401, detail={"code": "authentication_required", "message": "Sign in to continue."})
    return user


CurrentUser = Annotated[dict[str, str], Depends(get_current_user)]


@asynccontextmanager
async def lifespan(application: FastAPI):
    initialize_auth_store()
    yield


app = FastAPI(title="StudyPilot API", version="1.0.0", docs_url="/api/docs", redoc_url=None, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def check_browser_origin(request: Request, call_next):
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") not in ALLOWED_ORIGINS:
        return _public_error(403, "origin_not_allowed", "This request origin is not allowed.")
    if request.method == "POST" and request.url.path == f"{API_PREFIX}/documents":
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > MAX_UPLOAD_BYTES + 64 * 1024:
                    return _public_error(413, "file_too_large", f"The PDF must be no larger than {MAX_UPLOAD_SIZE_MB} MB.")
            except ValueError:
                return _public_error(400, "invalid_content_length", "The upload request size is invalid.")
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return _public_error(422, "invalid_request", "The request did not match the required format.")


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict):
        payload = exc.detail
    else:
        payload = {"code": "request_failed", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": payload}, headers=exc.headers)


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled API error on %s", request.url.path)
    return _public_error(500, "internal_error", "The request could not be completed.")


@app.get("/api/health")
def health_check():
    return {"status": "ok", "name": "StudyPilot API"}


@app.post(f"{API_PREFIX}/auth/register", status_code=201)
def register(credentials: Credentials, response: Response):
    email = _normalize_email(credentials.email)
    if find_user_by_email(email):
        raise HTTPException(status_code=409, detail={"code": "email_exists", "message": "An account with this email already exists."})
    password_hash, password_salt = _hash_password(credentials.password)
    try:
        user = create_user(email, password_hash, password_salt)
    except Exception:
        logger.exception("Account creation failed")
        raise HTTPException(status_code=409, detail={"code": "account_creation_failed", "message": "The account could not be created."})
    raw_session, _ = create_session(user["user_id"])
    _set_session_cookie(response, raw_session)
    return {"user": user}


@app.post(f"{API_PREFIX}/auth/login")
def login(credentials: Credentials, request: Request, response: Response):
    client_ip = request.client.host if request.client else "unknown"
    client_hash = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()
    retry_after = login_block_seconds(client_hash)
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail={"code": "login_rate_limited", "message": "Too many sign-in attempts. Try again later."},
            headers={"Retry-After": str(retry_after)},
        )
    email = _normalize_email(credentials.email)
    user_record = find_user_by_email(email)
    password_matches = (
        _password_matches(credentials.password, user_record["password_hash"], user_record["password_salt"])
        if user_record
        else _password_matches(credentials.password, "00" * 32, "00" * 16)
    )
    if not user_record or not password_matches:
        retry_after = record_failed_login(client_hash)
        if retry_after:
            raise HTTPException(
                status_code=429,
                detail={"code": "login_rate_limited", "message": "Too many sign-in attempts. Try again later."},
                headers={"Retry-After": str(retry_after)},
            )
        raise HTTPException(status_code=401, detail={"code": "invalid_credentials", "message": "Email or password is incorrect."})
    clear_login_attempts(client_hash)
    raw_session, _ = create_session(user_record["user_id"])
    _set_session_cookie(response, raw_session)
    return {"user": {"user_id": user_record["user_id"], "email": user_record["email"]}}


@app.post(f"{API_PREFIX}/auth/logout", status_code=204)
def logout(response: Response, studypilot_session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None):
    raw_session = _read_session_cookie(studypilot_session)
    if raw_session:
        delete_session(raw_session)
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, secure=APP_ENV != "development", samesite="lax")
    response.status_code = 204
    return response


@app.get(f"{API_PREFIX}/auth/me")
def current_account(user: CurrentUser):
    return {"user": user}


@app.post(f"{API_PREFIX}/documents", status_code=201)
async def upload_document(user: CurrentUser, file: UploadFile = File(...)):
    original_name = (file.filename or "").replace("\\", "/")
    filename = PurePosixPath(original_name).name.strip()
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=415, detail={"code": "unsupported_file_type", "message": "Upload a PDF file."})
    windows_device_name = filename.split(".", 1)[0].upper()
    if (
        not filename
        or filename.lower() == ".pdf"
        or filename in {".", ".."}
        or len(filename) > 180
        or any(ord(character) < 32 or ord(character) == 127 for character in filename)
        or windows_device_name in {"CON", "PRN", "AUX", "NUL"}
        or re.fullmatch(r"COM[1-9]|LPT[1-9]", windows_device_name)
    ):
        raise HTTPException(status_code=422, detail={"code": "invalid_filename", "message": "The uploaded filename is invalid."})

    existing_filter = {"$and": [{"user_id": user["user_id"]}, {"filename": filename}]}
    existing = get_collection().get(where=existing_filter, include=["metadatas"])
    if existing.get("ids"):
        raise HTTPException(status_code=409, detail={"code": "document_exists", "message": "A document with this filename already exists in your library."})

    size = 0
    try:
        with tempfile.TemporaryDirectory(prefix="studypilot_upload_") as temporary_directory:
            temporary_path = Path(temporary_directory) / filename
            with temporary_path.open("wb") as target:
                while chunk := await file.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_UPLOAD_BYTES:
                        raise HTTPException(status_code=413, detail={"code": "file_too_large", "message": f"The PDF must be no larger than {MAX_UPLOAD_SIZE_MB} MB."})
                    target.write(chunk)
            if size == 0:
                raise HTTPException(status_code=422, detail={"code": "empty_file", "message": "The uploaded file is empty."})
            try:
                with pymupdf.open(stream=temporary_path.read_bytes(), filetype="pdf") as document:
                    if document.needs_pass:
                        raise HTTPException(status_code=422, detail={"code": "encrypted_pdf", "message": "Password-protected PDFs are not supported."})
                    if document.page_count == 0:
                        raise HTTPException(status_code=422, detail={"code": "empty_pdf", "message": "The PDF does not contain any pages."})
            except HTTPException:
                raise
            except Exception as exc:
                raise HTTPException(status_code=422, detail={"code": "invalid_pdf", "message": "The uploaded file is not a valid PDF."}) from exc
            try:
                result = await run_in_threadpool(ingest_pdf, str(temporary_path), user["user_id"])
            except (ValueError, pymupdf.FileDataError) as exc:
                logger.info("PDF ingestion rejected for user %s: %s", user["user_id"], type(exc).__name__)
                raise HTTPException(status_code=422, detail={"code": "invalid_pdf", "message": "The PDF could not be read or contained no extractable text."}) from exc
            except Exception as exc:
                logger.exception("PDF ingestion failed for user %s", user["user_id"])
                raise HTTPException(status_code=500, detail={"code": "ingestion_failed", "message": "The document could not be processed."}) from exc
    finally:
        await file.close()

    return {key: result[key] for key in ("filename", "pages_extracted", "chunks_created", "chunks_stored")}


@app.get(f"{API_PREFIX}/documents")
def list_documents(user: CurrentUser):
    collection = get_collection()
    records = collection.get(where={"user_id": user["user_id"]}, include=["metadatas"])
    grouped: dict[str, dict[str, Any]] = {}
    for metadata in records.get("metadatas") or []:
        filename = metadata.get("filename", "")
        if not filename:
            continue
        entry = grouped.setdefault(filename, {"filename": filename, "pages_with_text": set(), "chunk_count": 0})
        entry["pages_with_text"].add(int(metadata.get("page_number", 0)))
        entry["chunk_count"] += 1
    items = [
        {"filename": entry["filename"], "pages_with_text": len(entry["pages_with_text"]), "chunk_count": entry["chunk_count"]}
        for entry in sorted(grouped.values(), key=lambda item: item["filename"].casefold())
    ]
    return {"items": items, "total": len(items)}


@app.delete(f"{API_PREFIX}/documents/{{filename}}", status_code=200)
def delete_document(filename: str, user: CurrentUser):
    collection = get_collection()
    scoped_filter = {"$and": [{"user_id": user["user_id"]}, {"filename": filename}]}
    records = collection.get(where=scoped_filter, include=[])
    count = len(records.get("ids") or [])
    if count:
        collection.delete(where=scoped_filter)
    return {"filename": filename, "chunks_deleted": count}


@app.post(f"{API_PREFIX}/assistant/questions")
def ask_question(request: QuestionRequest, user: CurrentUser):
    try:
        answer = answer_question(user_id=user["user_id"], question=request.question, n_results=request.n_results)
        return {"answer": answer}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "question_failed", "message": str(exc)}) from exc
    except RuntimeError as exc:
        logger.exception("Assistant provider unavailable")
        status = 503 if "API_KEY" in str(exc) or "missing" in str(exc).lower() else 502
        raise HTTPException(status_code=status, detail={"code": "assistant_unavailable", "message": "The AI assistant is temporarily unavailable."}) from exc
    except Exception as exc:
        logger.exception("Question answering failed for user %s", user["user_id"])
        raise HTTPException(status_code=502, detail={"code": "answer_generation_failed", "message": "An answer could not be generated right now."}) from exc


@app.post(f"{API_PREFIX}/quizzes", status_code=201)
def generate_quiz(request: QuizRequest, user: CurrentUser):
    try:
        questions = create_quiz(user_id=user["user_id"], topic=request.topic, num_questions=request.num_questions)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "quiz_generation_failed", "message": str(exc)}) from exc
    except RuntimeError as exc:
        logger.exception("Quiz provider unavailable")
        status = 503 if "API_KEY" in str(exc) or "missing" in str(exc).lower() else 502
        raise HTTPException(status_code=status, detail={"code": "quiz_generation_failed", "message": "A quiz could not be generated right now."}) from exc
    except Exception as exc:
        logger.exception("Quiz generation failed for user %s", user["user_id"])
        raise HTTPException(status_code=502, detail={"code": "quiz_generation_failed", "message": "A quiz could not be generated right now."}) from exc

    quiz_id, expires_at = save_quiz(user["user_id"], request.topic, questions)
    public_questions = [
        {"question_id": index, "question": question["question"], "options": question["options"]}
        for index, question in enumerate(questions)
    ]
    return {"quiz_id": quiz_id, "topic": request.topic, "questions": public_questions, "expires_at": expires_at}


@app.post(f"{API_PREFIX}/quizzes/{{quiz_id}}/submissions")
def submit_quiz_answers(quiz_id: str, submission: QuizSubmission, user: CurrentUser):
    quiz = get_quiz(user["user_id"], quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail={"code": "quiz_not_found", "message": "This quiz was not found or has expired."})
    if quiz["result"] is not None:
        return quiz["result"]

    expected_keys = {str(index) for index in range(len(quiz["questions"]))}
    if set(submission.answers) != expected_keys:
        raise HTTPException(status_code=400, detail={"code": "incomplete_answers", "message": "Choose one answer for every question."})
    if any(answer not in {"A", "B", "C", "D"} for answer in submission.answers.values()):
        raise HTTPException(status_code=400, detail={"code": "invalid_answer", "message": "Each answer must be A, B, C, or D."})

    result = submit_quiz(questions=quiz["questions"], student_answers=submission.answers)
    if not save_quiz_result(user["user_id"], quiz_id, result):
        latest = get_quiz(user["user_id"], quiz_id)
        if latest and latest["result"] is not None:
            return latest["result"]
        raise HTTPException(status_code=409, detail={"code": "quiz_already_submitted", "message": "This quiz has already been submitted."})
    return result
