from __future__ import annotations

import logging
import os
from pathlib import Path
from urllib.parse import urlparse

import httpx

from .schemas import Segment, Transcript


LOGGER = logging.getLogger(__name__)


class VibeVoiceASRClientError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        response_text: str | None = None,
        request_url: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.response_text = response_text
        self.request_url = request_url


class VibeVoiceASRClient:
    def __init__(self, base_url: str | None = None, timeout: float | None = None) -> None:
        self.base_url = base_url or os.getenv("VIBEVOICE_ASR_URL")
        self.timeout = timeout or float(os.getenv("VIBEVOICE_ASR_TIMEOUT", "300"))

    @property
    def enabled(self) -> bool:
        return bool(self.base_url)

    def _resolve_url(self, base_url: str | None = None) -> str | None:
        candidate = (base_url or self.base_url or "").strip()
        if not candidate:
            return None

        parsed = urlparse(candidate)
        if not parsed.scheme or not parsed.netloc:
            raise VibeVoiceASRClientError(
                "VibeVoice server URL must include scheme and host, for example https://example.trycloudflare.com"
            )

        path = parsed.path.rstrip("/")
        if path.endswith("/api/transcribe") or path.endswith("/transcribe"):
            return candidate

        return candidate.rstrip("/") + "/api/transcribe"

    async def transcribe_file(
        self,
        path: str | Path,
        hotwords: str | None = None,
        *,
        base_url: str | None = None,
    ) -> Transcript:
        resolved_url = self._resolve_url(base_url)
        if not resolved_url:
            LOGGER.info("mock transcript: path=%s", path)
            return self._mock_transcript(path, hotwords)

        file_path = Path(path)
        data = {"hotwords": hotwords or ""}
        files = {
            "file": (
                file_path.name,
                file_path.open("rb"),
                "application/octet-stream",
            )
        }

        try:
            LOGGER.info(
                "sending audio to VibeVoice: url=%s file=%s size=%s hotwords=%s",
                resolved_url,
                file_path.name,
                file_path.stat().st_size if file_path.exists() else "unknown",
                bool(hotwords),
            )
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(resolved_url, data=data, files=files)
                LOGGER.info(
                    "received response: url=%s status=%s content_type=%s",
                    str(response.request.url),
                    response.status_code,
                    response.headers.get("content-type"),
                )
                response.raise_for_status()
                try:
                    payload = response.json()
                except ValueError as exc:
                    raise VibeVoiceASRClientError(
                        "VibeVoice returned a non-JSON response",
                        status_code=response.status_code,
                        response_text=response.text[:2000],
                        request_url=str(response.request.url),
                    ) from exc
        except httpx.HTTPStatusError as exc:
            response = exc.response
            LOGGER.exception(
                "upstream VibeVoice error: url=%s status=%s",
                str(response.request.url) if response.request else self.base_url,
                response.status_code,
            )
            raise VibeVoiceASRClientError(
                f"VibeVoice returned HTTP {response.status_code}",
                status_code=response.status_code,
                response_text=response.text[:2000],
                request_url=str(response.request.url) if response.request else self.base_url,
            ) from exc
        except httpx.RequestError as exc:
            LOGGER.exception("could not reach VibeVoice endpoint: url=%s", resolved_url)
            raise VibeVoiceASRClientError(
                f"Could not reach VibeVoice endpoint: {exc.__class__.__name__}",
                request_url=resolved_url,
            ) from exc
        finally:
            files["file"][1].close()

        return self._normalize_payload(payload, file_path.name)

    def _mock_transcript(self, path: str | Path, hotwords: str | None) -> Transcript:
        name = Path(path).name
        text = (
            f"Mock transcript for {name}. "
            "Set VIBEVOICE_ASR_URL to connect a real VibeVoice service. "
            "This demo keeps the app usable without a model server. "
            + (f"Hotwords provided: {hotwords}." if hotwords else "")
        )
        segments = [
            Segment(start=0.0, end=4.0, speaker="Speaker 1", text=text),
        ]
        return Transcript(text=text, segments=segments, source="mock")

    def _normalize_payload(self, payload: dict, fallback_name: str) -> Transcript:
        if isinstance(payload, dict):
            text = (
                payload.get("text")
                or payload.get("transcript")
                or payload.get("content")
                or ""
            )
            raw_segments = payload.get("segments") or []
            segments = [
                Segment(
                    start=item.get("start"),
                    end=item.get("end"),
                    speaker=item.get("speaker") or item.get("who"),
                    text=item.get("text") or item.get("content") or "",
                )
                for item in raw_segments
                if isinstance(item, dict)
            ]

            if not text and segments:
                text = " ".join(segment.text for segment in segments).strip()

            return Transcript(
                text=text or f"Transcript returned for {fallback_name}, but response was empty.",
                segments=segments,
                source="vibevoice",
            )

        return Transcript(
            text=f"Transcript returned for {fallback_name}, but response was not JSON.",
            segments=[],
            source="vibevoice",
        )
