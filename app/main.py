from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.requests import Request

from .schemas import Transcript
from .summary import extract_action_items, summarize_transcript
from .vibevoice_client import VibeVoiceASRClient, VibeVoiceASRClientError


BASE_DIR = Path(__file__).resolve().parent
STATIC_INDEX = BASE_DIR / "static" / "index.html"
MAX_UPLOAD_MB = int(os.getenv("VIBEVOICE_MAX_UPLOAD_MB", "100"))
LOGGER = logging.getLogger(__name__)

app = FastAPI(title="VibeVoice Mini", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = VibeVoiceASRClient()


def _configure_logging() -> None:
    if logging.getLogger().handlers:
        return
    logging.basicConfig(
        level=os.getenv("VIBEVOICE_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(filename)s:%(lineno)d %(message)s",
    )


_configure_logging()


def _load_index_html() -> str:
    return STATIC_INDEX.read_text(encoding="utf-8")


async def _save_upload(upload: UploadFile) -> Path:
    suffix = Path(upload.filename or "audio.bin").suffix or ".bin"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp_path = Path(tmp.name)
    try:
        while chunk := await upload.read(1024 * 1024):
            tmp.write(chunk)
            LOGGER.debug("wrote upload chunk: file=%s bytes=%s", upload.filename, len(chunk))
    finally:
        tmp.close()
        await upload.close()
    LOGGER.info("saved upload: name=%s path=%s", upload.filename, tmp_path)
    return tmp_path


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    return HTMLResponse(_load_index_html())


@app.get("/api/health")
async def health() -> dict[str, object]:
    return {
        "ok": True,
        "asr_enabled": client.enabled,
        "max_upload_mb": MAX_UPLOAD_MB,
        "asr_url_set": bool(client.base_url),
    }


@app.post("/api/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    hotwords: str | None = Form(default=None),
    server_url: str | None = Form(default=None),
) -> dict[str, object]:
    LOGGER.info(
        "transcribe request received: filename=%s hotwords=%s server_url=%s",
        file.filename,
        bool(hotwords),
        bool(server_url),
    )
    upload_path = await _save_upload(file)
    try:
        transcript = await client.transcribe_file(upload_path, hotwords=hotwords, base_url=server_url)
        LOGGER.info("transcribe succeeded: filename=%s source=%s", file.filename, transcript.source)
    finally:
        upload_path.unlink(missing_ok=True)
        LOGGER.debug("deleted temp upload: path=%s", upload_path)

    return transcript.to_dict()


@app.post("/api/recap")
async def recap(payload: dict[str, object]) -> dict[str, object]:
    transcript_text = str(payload.get("text", "")).strip()
    summary = summarize_transcript(transcript_text)
    action_items = extract_action_items(transcript_text)
    return {
        "summary": summary,
        "action_items": action_items,
    }


@app.post("/api/analyze")
async def analyze(
    file: UploadFile = File(...),
    hotwords: str | None = Form(default=None),
    server_url: str | None = Form(default=None),
) -> dict[str, object]:
    LOGGER.info(
        "analyze request received: filename=%s hotwords=%s server_url=%s",
        file.filename,
        bool(hotwords),
        bool(server_url),
    )
    upload_path = await _save_upload(file)
    try:
        transcript: Transcript = await client.transcribe_file(
            upload_path,
            hotwords=hotwords,
            base_url=server_url,
        )
        LOGGER.info("analyze transcript ready: filename=%s source=%s", file.filename, transcript.source)
    except VibeVoiceASRClientError as exc:
        LOGGER.error(
            "analyze failed: filename=%s status=%s url=%s",
            file.filename,
            exc.status_code,
            exc.request_url,
        )
        return JSONResponse(
            status_code=502 if exc.status_code else 503,
            content={
                "ok": False,
                "error": str(exc),
                "upstream": {
                    "status_code": exc.status_code,
                    "request_url": exc.request_url,
                    "response_text": exc.response_text,
                },
                "where": {
                    "file": "app/main.py",
                    "function": "analyze",
                    "line": 103,
                },
            },
        )
    finally:
        upload_path.unlink(missing_ok=True)
        LOGGER.debug("deleted temp upload: path=%s", upload_path)

    summary = summarize_transcript(transcript.text)
    action_items = extract_action_items(transcript.text)
    return {
        "ok": True,
        "transcript": transcript.to_dict(),
        "summary": summary,
        "action_items": action_items,
    }


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    LOGGER.exception("unhandled exception for path=%s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "ok": False,
            "error": str(exc),
            "where": {
                "file": "app/main.py",
                "function": "unhandled_exception_handler",
            },
        },
    )
