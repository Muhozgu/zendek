# Zendek

Zendek is a local development prototype for an AI-powered player-support chat
experience. A React frontend connects to a Python API, which retrieves live
sports fixtures and odds from ESPN and sends the resulting context to
the NVIDIA AI model.

## Architecture

```text
Browser
  └─ React frontend (Vite)
       └─ POST http://127.0.0.1:8000/api/chat
            └─ backend/api.py (FastAPI)
                  ├─ backend/sports.py (ESPN data)
                  ├─ backend/sports_chat.py (sports intent routing)
                  └─ backend/zendek.py (AI formatting)
                       └─ NVIDIA API
```

The browser sends a message and recent conversation history to the FastAPI
endpoint and displays the returned reply. Sports requests are routed to
ESPN, normalized by the backend, and supplied to the AI as context. The
AI formats that data but does not calculate or invent fixtures or odds.

The API also exposes:

- `GET /api/sports`
- `GET /api/matches/today?timezone=Europe/London&sport=basketball`
- `GET /api/matches?date=2026-12-21&timezone=UTC&sport=all`
- `GET /api/matches/next?team=Liverpool&sport=football`
- `GET /api/matches/{fixture_id}/odds?sport=basketball`

The backend reads API keys from `backend/.env`; keys must never be placed in
frontend code.

## Why these tools?

- **React + Vite:** Provides the interactive frontend and local development
  server with hot reload.
- **FastAPI:** Provides a small HTTP/JSON layer, validates incoming requests,
  and generates the interactive API docs at `/docs`.
- **Uvicorn:** Runs the FastAPI app as a local web server.
- **CORS middleware:** Allows the browser page on port `8443` to call the API
  on port `8000`. Different ports are different browser origins.
- **OpenAI-compatible NVIDIA SDK:** Lets the backend call the configured
  NVIDIA model.
- **ESPN public Site API:** Supplies fixtures, historical match data, and
  pre-match odds across supported sports without a provider API key.
- **`python-dotenv`:** Loads local settings from `backend/.env` without
  hard-coding secrets in source code.

The servers and settings below are for local development, not production
deployment.

## Requirements

- Python installed and available in PowerShell as `python`
- Node.js 22
- pnpm 10.34.3
- A NVIDIA API key

## Setup (Windows PowerShell)

### 1. Create a Python environment and install dependencies

From the repository root:

```powershell
cd C:\Users\muhoz\Projects\zendek\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r ..\requirements.txt
```

The virtual environment keeps this project's Python packages separate from
other projects.

### 2. Configure the backend

Create or edit `backend/.env` and add your own key:

```dotenv
NVIDIA_API_KEY=your_nvidia_api_key
```

Optionally select a NVIDIA model:

```dotenv
NVIDIA_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b
```

Keep `.env` private. Do not commit or share the API key.

### 3. Start the backend

In a PowerShell terminal, from the `backend` directory:

```powershell
cd C:\Users\muhoz\Projects\zendek\backend
.\.venv\Scripts\python.exe -m uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

Keep this terminal open. Visit <http://127.0.0.1:8000/docs> to view the API
docs. The `POST /api/chat` endpoint accepts a JSON body such as:

```json
{
  "message": "How do decimal odds work?"
}
```

Trying a sports request sends a real request to ESPN. Trying a normal chat
request sends a real request to NVIDIA.

### 4. Start the frontend

Open a second PowerShell terminal and run:

```powershell
cd C:\Users\muhoz\Projects\zendek\frontend
corepack enable
corepack prepare pnpm@10.34.3 --activate
pnpm install
pnpm dev
```

Keep this terminal open too, then visit <http://localhost:8443>. Send a message
to check that the frontend receives a reply from the backend.

To use a different backend URL, create `frontend/.env.local`:

```dotenv
VITE_API_URL=http://127.0.0.1:8000/api/chat
```

Stop either server with `Ctrl+C` in its terminal.

## Local connection settings

- The frontend sends requests to `http://127.0.0.1:8000/api/chat` by default.
- The API allows frontend origins `http://localhost:8443` and
  `http://127.0.0.1:8443` in `backend/api.py`.

If you change the frontend port, update the allowed origins in `backend/api.py`.
If you change the API host or port, update `VITE_API_URL` in the frontend.

## Troubleshooting

- **`NVIDIA_API_KEY is missing`:** Check that the key is set in `backend/.env`
  and that the file is named exactly `.env`.
- **`ModuleNotFoundError`:** Install the packages using the virtual
  environment's Python command shown above.
- **The chat reports it could not connect:** Check that both servers are
  running and that `VITE_API_URL` matches the backend.
- **A CORS error appears in the browser:** Check that the frontend's exact
  origin (scheme, hostname, and port) is listed in `backend/api.py`.
- **The API returns an error:** Check the backend terminal for details. Do not
  share your `.env` contents or API key when asking for help.

## Current limitations

- This is a local prototype; the development servers are not configured for
  public deployment.
- There is no user authentication, persistent chat storage, or production
  error handling.
- ESPN's public endpoint may change without notice and may not expose every
  competition or historical date. Cricket is not currently available through
  the ESPN Site API used by this adapter.
