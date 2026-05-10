<p align="center">
  <img src="assets/logo.svg" alt="VibeVoice Mini logo" width="180" />
</p>

<h1 align="center">VibeVoice Mini</h1>

<p align="center">
  A clean Python client for hosted VibeVoice transcription.
</p>

<p align="center">
  Upload audio, send it to a hosted VibeVoice server, and read the transcript in a polished browser UI.
</p>

---

VibeVoice Mini is intentionally split into two parts:

- this client app, which handles upload, UI, and response formatting
- a separate hosted VibeVoice server, which performs the actual transcription

## What this project does

- Upload an audio file from the browser
- Send the file to a hosted VibeVoice endpoint
- Show the transcript, summary, action items, and segments
- Let you enter hotwords for names, acronyms, and domain terms
- Fall back to mock output when no VibeVoice server is configured

## At a glance

| Layer | Responsibility |
| --- | --- |
| Browser UI | File upload, server URL entry, hotwords, and result display |
| FastAPI client | Upload handling, request logging, error reporting |
| Hosted VibeVoice server | Speech-to-text inference |

## What is included

- FastAPI backend
- Single-page browser UI
- VibeVoice HTTP client adapter
- Simple transcript summary and action item generation
- Helpful logs and error reporting

## What is not included

- No VibeVoice model weights
- No local ASR inference engine
- No Colab notebook or tunnel setup inside this repo

You connect this client to a VibeVoice server that is already running somewhere else, for example on Colab, a GPU VM, or a local machine.

## How it works

The app accepts a server URL in two ways:

- in the browser UI, using the `Server URL` field
- through the `VIBEVOICE_ASR_URL` environment variable

The UI field wins for that request.

You can paste either:

- the tunnel root, for example `https://xxxx.trycloudflare.com`
- or the full transcription endpoint, for example `https://xxxx.trycloudflare.com/api/transcribe`

If you paste the root URL, the app appends `/api/transcribe` automatically.

If no server URL is provided, the app still runs, but it uses mock transcript data so you can test the interface without a model server.

Typical request flow:

1. Open the local web app.
2. Paste the hosted VibeVoice URL.
3. Choose an audio file.
4. Add hotwords if you want to bias recognition.
5. Submit the form.
6. The app uploads the file to the hosted server, receives the transcript, and renders it in structured sections.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload
```

Open:

- `http://127.0.0.1:8000`

In the UI:

1. Paste your hosted VibeVoice URL.
2. Select an audio file.
3. Optionally add hotwords.
4. Click **Analyze audio**.

If you do not have a hosted server yet, the page still loads and uses mock transcript data so you can validate the interface.

## Environment Variables

- `VIBEVOICE_ASR_URL`: default hosted ASR endpoint
- `VIBEVOICE_ASR_TIMEOUT`: HTTP timeout in seconds, default `300`
- `VIBEVOICE_MAX_UPLOAD_MB`: upload limit in MB, default `100`
- `VIBEVOICE_LOG_LEVEL`: logging level such as `INFO` or `DEBUG`

Example:

```bash
export VIBEVOICE_ASR_URL="https://xxxx.trycloudflare.com"
export VIBEVOICE_LOG_LEVEL="DEBUG"
```

## API

### `GET /api/health`

Returns a basic health check and whether a server URL is configured.

### `POST /api/analyze`

Accepts multipart form data:

- `file`: audio file
- `hotwords`: optional free-form text
- `server_url`: optional hosted VibeVoice URL

Returns:

- `transcript`
- `summary`
- `action_items`

This is the main endpoint used by the browser UI.

### `POST /api/transcribe`

Passthrough transcription endpoint that returns transcript JSON.

### `POST /api/recap`

Takes transcript text and returns a simple summary and action items.

## UI Notes

- The server URL you enter is saved in browser storage.
- Results are shown in separate sections instead of raw JSON.
- Errors include the upstream URL, status code, and a location hint in the local app.
- Hotwords are passed through to the hosted server as free-form text.

## Troubleshooting

### The app shows mock output

No server URL was provided. Paste your hosted VibeVoice URL into the UI or set `VIBEVOICE_ASR_URL`.

### The app returns a 502

The client reached the hosted server, but the server returned an error. Check the Colab or VibeVoice server logs.

### The app returns a 524

The hosted server took too long to respond through the tunnel. Try a shorter audio file, lower generation settings on the server, or a warm runtime.

### The hosted server returns OOM errors

The GPU runtime is too full. Restart the runtime, lower the generation budget, or use a shorter clip.

## Project Layout

- `app/main.py`: FastAPI routes and request handling
- `app/vibevoice_client.py`: VibeVoice HTTP adapter
- `app/summary.py`: recap and action-item helpers
- `app/static/index.html`: browser UI
- `tests/test_summary.py`: basic summary tests

## Suggested demo flow

If you are showing this project to someone, the best sequence is:

1. Start the local app.
2. Paste the hosted server URL.
3. Upload a short audio clip.
4. Run once without hotwords.
5. Run again with hotwords.
6. Compare the transcript output side by side.

## Next Step

To use this client with real audio transcription:

1. Start a hosted VibeVoice server.
2. Paste the hosted URL into the UI.
3. Upload audio and review the transcript output.

If you want to improve the app further, the next natural step is to add chunked uploads or job polling for longer audio files.
