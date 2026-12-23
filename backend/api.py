import os
from datetime import date
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sports import (
    SportsAPIError,
    date_for_timezone,
    filter_matches_by_league,
    get_fixture_by_id,
    get_matches_for_date,
    get_next_match_for_team,
    get_odds_for_fixture,
    get_available_sports,
)
from sports_chat import get_sports_reply
from zendek import chat

app = FastAPI()

allowed_origins = [
    "http://localhost:8443",
    "http://127.0.0.1:8443",
]
frontend_url = os.getenv("FRONTEND_URL")
if frontend_url:
    allowed_origins.append(frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class HistoryMessage(BaseModel):
    role: str
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: List[HistoryMessage] = Field(default_factory=list)
    timezone: str = Field(default="UTC", min_length=1, max_length=80)


class ChatResponse(BaseModel):
    reply: str


class MatchResponse(BaseModel):
    fixture_id: int
    sport: str
    league_id: Optional[int] = None
    league: str
    home_team: str
    away_team: str
    kickoff_time: str
    status: str
    has_odds: bool


class MatchesResponse(BaseModel):
    date: str
    timezone: str
    league: Optional[str] = None
    matches: List[MatchResponse]


class OddsResponseEntry(BaseModel):
    fixture_id: int
    bookmaker_id: int
    bookmaker: str
    home_win: float
    draw: float
    away_win: float
    updated_at: str


class OddsResponse(BaseModel):
    fixture: MatchResponse
    odds: List[OddsResponseEntry]


class NextMatchResponse(BaseModel):
    team: str
    fixture: Optional[MatchResponse] = None


@app.post("/api/chat", response_model=ChatResponse)
def send_chat_message(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message must not be empty.")

    if len(request.history) > 20:
        raise HTTPException(
            status_code=422,
            detail="Conversation history may contain at most 20 messages.",
        )
    for item in request.history:
        if item.role not in ("user", "assistant"):
            raise HTTPException(
                status_code=422,
                detail="History roles must be 'user' or 'assistant'.",
            )

    history = [
        {"role": item.role, "content": item.content}
        for item in request.history
    ]
    try:
        reply = get_sports_reply(
            message,
            conversation_history=history,
            timezone=request.timezone,
        )
        if reply is None:
            reply = chat(message, conversation_history=history)
    except SportsAPIError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return ChatResponse(reply=reply)


@app.get("/api/sports", response_model=List[str])
def get_sports() -> List[str]:
    return get_available_sports()


@app.get("/api/matches/today", response_model=MatchesResponse)
def get_today_matches(
    timezone: str = Query("UTC", min_length=1, max_length=80),
    sport: str = Query("all", min_length=1, max_length=80),
    league: Optional[str] = Query(None, min_length=1, max_length=100),
) -> MatchesResponse:
    try:
        requested_date = date_for_timezone(timezone)
        matches = get_matches_for_date(
            requested_date,
            timezone,
            sport,
            league,
        )
        matches = filter_matches_by_league(matches, league)
    except SportsAPIError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return MatchesResponse(
        date=requested_date.isoformat(),
        timezone=timezone,
        league=league,
        matches=matches,
    )


@app.get("/api/matches", response_model=MatchesResponse)
def get_matches(
    requested_date: date = Query(..., alias="date"),
    timezone: str = Query("UTC", min_length=1, max_length=80),
    sport: str = Query("all", min_length=1, max_length=80),
    league: Optional[str] = Query(None, min_length=1, max_length=100),
) -> MatchesResponse:
    try:
        matches = get_matches_for_date(
            requested_date,
            timezone,
            sport,
            league,
        )
        matches = filter_matches_by_league(matches, league)
    except SportsAPIError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return MatchesResponse(
        date=requested_date.isoformat(),
        timezone=timezone,
        league=league,
        matches=matches,
    )


@app.get("/api/matches/{fixture_id}/odds", response_model=OddsResponse)
def get_match_odds(
    fixture_id: int,
    sport: str = Query("all", min_length=1, max_length=80),
) -> OddsResponse:
    if fixture_id <= 0:
        raise HTTPException(
            status_code=422,
            detail="fixture_id must be a positive integer.",
        )
    try:
        fixture = get_fixture_by_id(fixture_id, sport)
        odds = get_odds_for_fixture(fixture_id, sport)
    except SportsAPIError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    return OddsResponse(fixture=fixture, odds=odds)


@app.get("/api/matches/next", response_model=NextMatchResponse)
def get_next_match(
    team: str = Query(..., min_length=1, max_length=100),
    sport: str = Query("all", min_length=1, max_length=80),
) -> NextMatchResponse:
    try:
        fixture = get_next_match_for_team(team, sport)
    except SportsAPIError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return NextMatchResponse(team=team, fixture=fixture)