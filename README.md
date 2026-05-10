# VibeVoice Mini

A small Python app that turns audio into searchable notes:

1. Upload an audio file.
2. Send it to a VibeVoice ASR endpoint.
3. Generate a short recap from the transcript.
4. View everything in a simple browser UI.

## Why this project

VibeVoice is strongest for speech recognition and long-form audio workflows. This mini project keeps the app logic in Python and treats VibeVoice as the model backend.

## What ships here

- FastAPI backend
- Single-page upload UI
- ASR client adapter with a mock fallback
- Lightweight extractive recap generator

## How it works

The app looks for a hosted VibeVoice URL in the UI or `VIBEVOICE_ASR_URL`.

- If you paste a URL in the page, the app sends the uploaded audio there.
- If the variable is set, it is used as the default value.
- If it is not set, the app returns a mock transcript so the UI and API can still be exercised.

You can wire the client to your own VibeVoice serving setup later.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

## Environment variables

- `VIBEVOICE_ASR_URL`: optional ASR service URL
- `VIBEVOICE_ASR_TIMEOUT`: optional HTTP timeout in seconds, default `300`
- `VIBEVOICE_MAX_UPLOAD_MB`: optional upload cap, default `100`

## UI flow

- Paste your hosted Colab or tunnel URL into the `Server URL` field.
- Leave it as the tunnel root, or paste the full `/api/transcribe` URL.
- The page remembers the last URL in browser storage.

## API

- `POST /api/transcribe`
- `POST /api/recap`
- `GET /api/health`

## Next step

After this scaffold, the only project-specific work is pointing `VIBEVOICE_ASR_URL` at your real VibeVoice deployment and matching the response format in `app/vibevoice_client.py`.
