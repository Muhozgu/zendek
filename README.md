# Zendek

Zendek is a local development prototype for an AI-powered player-support chat
experience. The frontend is a static HTML, CSS, and JavaScript app. A Python API
connects it to the existing chat service, which sends prompts to Groq.

## Architecture

```text
Browser
  └─ frontend/index.html + app.js
       └─ POST http://127.0.0.1:8000/api/chat
            └─ backend/api.py (FastAPI)
                 └─ backend/zendek.py (chat service)
                      └─ Groq API
```

The browser sends a message to the FastAPI endpoint and displays the returned
reply. The Groq API key is read by the backend from `backend/.env`; it must
never be placed in frontend code.

The current endpoint sends each message independently. Although the chat
service can accept conversation history, the API and frontend do not send or
store it yet.

## Why these tools?

- **HTML, CSS, and JavaScript:** The preview is a small static UI, so it does
  not need a frontend framework, build step, or Node.js.
- **Python's `http.server`:** Serves the frontend over HTTP for local
  development. This is more reliable than opening the page as a `file://` URL.
- **FastAPI:** Provides a small HTTP/JSON layer, validates incoming requests,
  and generates the interactive API docs at `/docs`.
- **Uvicorn:** Runs the FastAPI app as a local web server.
- **CORS middleware:** Allows the browser page on port `5500` to call the API
  on port `8000`. Different ports are different browser origins.
- **Groq's Python SDK:** Lets the backend call the configured Groq model.
- **`python-dotenv`:** Loads local settings from `backend/.env` without
  hard-coding secrets in source code.

The servers and settings below are for local development, not production
deployment.

## Requirements

- Python installed and available in PowerShell as `python`
- A Groq API key

## Setup (Windows PowerShell)

### 1. Create a Python environment and install dependencies

From the repository root:

```powershell
cd C:\Users\muhoz\Projects\zendek\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install fastapi uvicorn groq python-dotenv
```

The virtual environment keeps this project's Python packages separate from
other projects.

### 2. Configure the backend

Create or edit `backend/.env` and add your own key:

```dotenv
GROQ_API_KEY=your_groq_api_key
```

Optionally select a model; if omitted, the service uses `allam-2-7b`:

```dotenv
GROQ_MODEL=allam-2-7b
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

Trying the endpoint sends a real request to Groq and may use your API quota.

### 4. Start the frontend

Open a second PowerShell terminal and run this from the repository root:

```powershell
cd C:\Users\muhoz\Projects\zendek
python -m http.server 5500 --directory frontend
```

Keep this terminal open too, then visit <http://localhost:5500>. Send a message
to check that the frontend receives a reply.

Stop either server with `Ctrl+C` in its terminal.

## Local connection settings

- The frontend sends requests to `http://127.0.0.1:8000/api/chat` in
  `frontend/app.js`.
- The API allows frontend origins `http://localhost:5500` and
  `http://127.0.0.1:5500` in `backend/api.py`.

If you change the frontend port, update the allowed origins in `backend/api.py`.
If you change the API host or port, update the URL in `frontend/app.js` as well.

## Troubleshooting

- **`GROQ_API_KEY is missing`:** Check that the key is set in `backend/.env`
  and that the file is named exactly `.env`.
- **`ModuleNotFoundError`:** Install the packages using the virtual
  environment's Python command shown above.
- **The chat reports it could not connect:** Check that both servers are
  running and that the API URL in `frontend/app.js` matches the backend.
- **A CORS error appears in the browser:** Check that the frontend's exact
  origin (scheme, hostname, and port) is listed in `backend/api.py`.
- **The API returns an error:** Check the backend terminal for details. Do not
  share your `.env` contents or API key when asking for help.

## Current limitations

- This is a local prototype; the development servers are not configured for
  public deployment.
- Conversation history is not sent between requests, so replies do not yet
  have context from earlier messages.
- There is no user authentication, persistent chat storage, or production
  error handling.
