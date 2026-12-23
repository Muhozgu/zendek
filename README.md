# Zendek

Zendek is a local, full-stack customer-support prototype built around an
AI-powered chat experience. It combines a React interface, a FastAPI backend,
live sports data from ESPN, and NVIDIA-hosted AI responses.

The application routes sports questions to structured ESPN data before asking
the AI to format the answer. This keeps fixture, team, schedule, and odds
information grounded in the data returned by the application.

## Highlights

- AI-assisted customer-support chat with conversation history
- Live and historical sports fixtures from ESPN
- Multi-sport routing with 16 supported sports categories
- League filtering, next-match lookup, and pre-match odds
- Plain-text responses without Markdown asterisks or bullet syntax
- FastAPI documentation at `/docs`
- Local development with Vite hot reload and Uvicorn auto-reload

## Architecture

```text
Browser
  |
  | POST /api/chat
  v
React frontend (Vite)
  |
  | HTTP/JSON
  v
FastAPI backend
  |
  +-- sports_chat.py ---- Detects sports requests and builds context
  +-- sports.py --------- Fetches and normalizes ESPN data
  +-- zendek.py --------- Sends prompts to the NVIDIA model
  |
  +-- ESPN public JSON API
  +-- NVIDIA OpenAI-compatible API
```

For a sports request, the backend retrieves relevant data from ESPN, normalizes
it into a consistent response shape, and supplies it to the AI as context. The
AI formats the supplied data but does not calculate or invent match details.

For a normal support request, the backend sends the message directly to the
configured NVIDIA model.

## Technology

### Frontend

- React 19
- TypeScript
- Vite 7
- Tailwind CSS 4
- pnpm

### Backend

- Python
- FastAPI
- Uvicorn
- OpenAI-compatible NVIDIA SDK
- `python-dotenv`

### Data provider

- ESPN public Site API
- No ESPN API key is required

ESPN's public endpoints are unofficial and may change without notice. They are
appropriate for a local prototype but should not be treated as a production
service-level agreement.

## Supported sports

The backend currently supports these ESPN sport categories:

| Sport category | Primary league |
| --- | --- |
| Australian football | AFL |
| Baseball | MLB |
| Basketball | NBA |
| Field hockey | NCAA women's field hockey |
| Football | NFL |
| Golf | PGA Tour |
| Hockey | NHL |
| Lacrosse | PLL |
| MMA | UFC |
| Racing | Formula 1 |
| Rugby | Gallagher Premiership |
| Rugby league | NRL |
| Soccer | All available soccer leagues |
| Tennis | ATP |
| Volleyball | NCAA women's volleyball |
| Water polo | NCAA men's water polo |

The chat recognizes common aliases such as NBA, WNBA, NFL, NHL, UFC, ATP,
WTA, Premier League, and Champions League.

Cricket is not included because the ESPN Site API endpoints used by this
application do not expose a usable cricket scoreboard route.

## Requirements

- Python 3.10 or newer
- Node.js 22
- pnpm
- A NVIDIA API key
- Internet access for ESPN and NVIDIA requests

## Local setup

The commands below use Windows PowerShell.

### 1. Create the Python environment

From the repository root:

```powershell
cd C:\Users\muhoz\Projects\zendek\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r ..\requirements.txt
```

The virtual environment keeps project dependencies separate from other Python
projects.

### 2. Configure the backend

Create `backend/.env`:

```dotenv
NVIDIA_API_KEY=your_nvidia_api_key
```

Optionally select another NVIDIA model:

```dotenv
NVIDIA_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b
```

You can also override the ESPN base URL for testing:

```dotenv
ESPN_API_BASE_URL=https://site.api.espn.com/apis/site/v2/sports
```

Keep `.env` private. Never commit API keys or place them in frontend code.

### 3. Start the backend

```powershell
cd C:\Users\muhoz\Projects\zendek\backend
.\.venv\Scripts\python.exe -m uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

The backend is available at:

- API: <http://127.0.0.1:8000>
- Interactive documentation: <http://127.0.0.1:8000/docs>
- OpenAPI schema: <http://127.0.0.1:8000/openapi.json>

### 4. Install and start the frontend

Open a second PowerShell terminal:

```powershell
cd C:\Users\muhoz\Projects\zendek\frontend
corepack enable
pnpm install
pnpm dev
```

Open <http://localhost:8443>.

The frontend defaults to:

```text
http://127.0.0.1:8000/api/chat
```

To use another backend URL, create `frontend/.env.local`:

```dotenv
VITE_API_URL=http://127.0.0.1:8000/api/chat
```

Restart Vite after changing environment variables.

## API

### Chat

```http
POST /api/chat
Content-Type: application/json
```

```json
{
  "message": "What NBA games are on today?",
  "history": [],
  "timezone": "UTC"
}
```

Response:

```json
{
  "reply": "..."
}
```

Conversation history accepts at most 20 messages. Each history item must use
the `user` or `assistant` role.

### Available sports

```http
GET /api/sports
```

Returns the sport categories supported by the backend.

### Today's matches

```http
GET /api/matches/today?timezone=Europe/London&sport=basketball
```

Optional query parameters:

- `timezone`: IANA timezone, default `UTC`
- `sport`: sport category or alias, default `all`
- `league`: case-insensitive league name filter

### Matches for a date

```http
GET /api/matches?date=2026-12-21&timezone=UTC&sport=all
```

The `date` parameter uses ISO format (`YYYY-MM-DD`). This endpoint supports
historical and future dates that ESPN exposes.

### Next match

```http
GET /api/matches/next?team=Liverpool&sport=soccer
```

The team name is matched against ESPN search results. The backend searches
future dates for the first available fixture.

### Fixture odds

```http
GET /api/matches/401910172/odds?sport=basketball
```

The backend converts ESPN American moneyline values into decimal odds. A
fixture may return an empty odds list when ESPN has no available odds.

## Data behavior

- ESPN responses are normalized into a common fixture structure.
- Fixture responses include sport, league, teams, kickoff time, status, and
  odds availability.
- ESPN's all-sports soccer route is used for soccer because it returns fixtures
  across available soccer leagues.
- Other sport categories use their primary league route.
- Results are cached in memory to reduce repeated ESPN requests.
- Cache entries are process-local and reset when the backend restarts.

## Project structure

```text
zendek/
|-- backend/
|   |-- api.py          FastAPI routes and request validation
|   |-- sports.py       ESPN access, normalization, and caching
|   |-- sports_chat.py  Sports intent routing and AI context
|   |-- zendek.py       NVIDIA chat client and system prompt
|   `-- .env            Local secrets (not committed)
|-- frontend/
|   |-- src/
|   |   |-- App.tsx     Chat interface and response formatting
|   |   `-- main.tsx    React entry point
|   |-- vite.config.ts  Vite configuration
|   `-- package.json    Frontend dependencies and scripts
|-- requirements.txt    Python dependencies
`-- README.md
```

## Development commands

### Backend

```powershell
cd C:\Users\muhoz\Projects\zendek\backend
.\.venv\Scripts\python.exe -m uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

```powershell
cd C:\Users\muhoz\Projects\zendek\frontend
pnpm dev
pnpm build
pnpm preview
pnpm format
```

## Troubleshooting

### `NVIDIA_API_KEY is missing`

Confirm that `backend/.env` exists and contains a valid `NVIDIA_API_KEY`.

### `ModuleNotFoundError`

Install dependencies through the virtual environment:

```powershell
cd C:\Users\muhoz\Projects\zendek\backend
.\.venv\Scripts\python.exe -m pip install -r ..\requirements.txt
```

### The frontend cannot reach the backend

- Confirm that Uvicorn is running on port `8000`.
- Confirm `VITE_API_URL` points to `/api/chat`.
- Restart Vite after changing `.env.local`.

### CORS errors

The backend permits:

- `http://localhost:8443`
- `http://127.0.0.1:8443`

If `FRONTEND_URL` is set in `backend/.env`, that origin is also permitted.
Update the allowed origins in `backend/api.py` when using another frontend
host or port.

### ESPN returns no data

ESPN may have no event for the requested date, league, or sport. Availability
depends on ESPN's current public data and may differ for historical dates.

## Limitations

- This repository is a local development prototype, not a production-ready
  deployment.
- There is no authentication, persistent chat storage, database, or production
  error monitoring.
- ESPN's public API is unofficial and can change without notice.
- ESPN availability varies by sport, competition, date, and region.
- Odds availability is not guaranteed for every fixture.
- AI responses should be reviewed for accuracy and responsible use.
