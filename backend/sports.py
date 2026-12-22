"""Sportmonks football data access and response normalization."""

import json
import os
import threading
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().with_name(".env"))

DEFAULT_API_BASE_URL = "https://api.sportmonks.com/v3/football"
FIXTURE_CACHE_TTL_SECONDS = 300
ODDS_CACHE_TTL_SECONDS = 60
TEAM_CACHE_TTL_SECONDS = 3600

_cache: Dict[str, Tuple[float, Any]] = {}
_cache_lock = threading.Lock()


class SportsAPIError(RuntimeError):
    """A safe, user-facing Sportmonks API error."""


def _get_token() -> str:
    token = os.getenv("SPORTS_API_KEY", "").strip()
    if not token:
        raise SportsAPIError(
            "SPORTS_API_KEY is missing. Add it to backend/.env or the environment."
        )
    return token


def _get_base_url() -> str:
    return os.getenv(
        "SPORTMONKS_API_BASE_URL", DEFAULT_API_BASE_URL
    ).rstrip("/")


def _request(path: str, params: Dict[str, Any]) -> Dict[str, Any]:
    query = urlencode(params)
    url = f"{_get_base_url()}/{path.lstrip('/')}?{query}"
    request = Request(
        url,
        headers={
            "Authorization": _get_token(),
            "Accept": "application/json",
        },
    )

    try:
        with urlopen(request, timeout=15) as response:
            body = response.read().decode("utf-8")
    except HTTPError as error:
        if error.code == 401:
            message = "Sportmonks rejected the configured API key."
        elif error.code == 403:
            message = "Your Sportmonks subscription does not permit this request."
        elif error.code == 429:
            message = "The Sportmonks request limit has been reached."
        else:
            message = f"Sportmonks request failed with HTTP status {error.code}."
        raise SportsAPIError(message) from error
    except URLError as error:
        raise SportsAPIError("Could not reach the Sportmonks API.") from error

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as error:
        raise SportsAPIError("Sportmonks returned invalid JSON.") from error

    if not isinstance(payload, dict):
        raise SportsAPIError("Sportmonks returned an unexpected response.")
    return payload


def _get_cached(key: str) -> Optional[Any]:
    now = time.monotonic()
    with _cache_lock:
        item = _cache.get(key)
        if item is None:
            return None
        expires_at, value = item
        if expires_at <= now:
            del _cache[key]
            return None
        return value


def _set_cached(key: str, value: Any, ttl_seconds: int) -> None:
    with _cache_lock:
        _cache[key] = (time.monotonic() + ttl_seconds, value)


def date_for_timezone(timezone: str) -> date:
    """Return today's date in the requested IANA timezone."""
    try:
        zone = ZoneInfo(timezone)
    except ZoneInfoNotFoundError as error:
        raise ValueError(f"Unknown timezone: {timezone}") from error
    return datetime.now(zone).date()


def _participant_names(fixture: Dict[str, Any]) -> Tuple[str, str]:
    home_team = ""
    away_team = ""
    participants = fixture.get("participants")
    if isinstance(participants, list):
        for participant in participants:
            if not isinstance(participant, dict):
                continue
            name = participant.get("name")
            meta = participant.get("meta")
            location = meta.get("location") if isinstance(meta, dict) else None
            if location == "home" and isinstance(name, str):
                home_team = name
            elif location == "away" and isinstance(name, str):
                away_team = name

    if home_team and away_team:
        return home_team, away_team

    name = fixture.get("name")
    if isinstance(name, str) and " vs " in name:
        home_team, away_team = name.split(" vs ", 1)
    return home_team.strip(), away_team.strip()


def _normalize_fixture(fixture: Dict[str, Any]) -> Dict[str, Any]:
    home_team, away_team = _participant_names(fixture)
    league = fixture.get("league")
    league_name = league.get("name") if isinstance(league, dict) else None
    state = fixture.get("state")
    status = state.get("name") if isinstance(state, dict) else None
    if not status:
        status = state.get("state") if isinstance(state, dict) else None

    return {
        "fixture_id": fixture.get("id"),
        "league_id": fixture.get("league_id"),
        "league": league_name or "",
        "home_team": home_team,
        "away_team": away_team,
        "kickoff_time": fixture.get("starting_at") or "",
        "status": status or "Unknown",
        "has_odds": bool(fixture.get("has_odds")),
    }


def _normalize_matches(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    data = payload.get("data")
    if not isinstance(data, list):
        raise SportsAPIError("Sportmonks returned no fixture list.")
    return [
        _normalize_fixture(fixture)
        for fixture in data
        if isinstance(fixture, dict)
    ]


def get_matches_for_date(
    requested_date: date,
    timezone: str = "UTC",
) -> List[Dict[str, Any]]:
    """Return normalized fixtures for one date in the requested timezone."""
    if not isinstance(requested_date, date):
        raise TypeError("requested_date must be a datetime.date.")

    cache_key = f"fixtures:{requested_date.isoformat()}:{timezone}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    payload = _request(
        f"fixtures/date/{requested_date.isoformat()}",
        {
            "include": "participants;league;state",
            "timezone": timezone,
        },
    )
    matches = _normalize_matches(payload)
    _set_cached(cache_key, matches, FIXTURE_CACHE_TTL_SECONDS)
    return matches


def get_fixture_by_id(fixture_id: int) -> Dict[str, Any]:
    """Return one normalized fixture."""
    if fixture_id <= 0:
        raise ValueError("fixture_id must be a positive integer.")

    cache_key = f"fixture:{fixture_id}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    payload = _request(
        f"fixtures/{fixture_id}",
        {"include": "participants;league;state"},
    )
    data = payload.get("data")
    if not isinstance(data, dict):
        raise SportsAPIError("Sportmonks returned no fixture.")
    fixture = _normalize_fixture(data)
    _set_cached(cache_key, fixture, FIXTURE_CACHE_TTL_SECONDS)
    return fixture


def get_next_match_for_team(team_name: str) -> Optional[Dict[str, Any]]:
    """Return the next upcoming fixture for a team across all competitions."""
    clean_name = team_name.strip()
    if not clean_name:
        raise ValueError("team_name must not be empty.")

    cache_key = f"next-match:{clean_name.casefold()}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    payload = _request(
        f"teams/search/{quote(clean_name, safe='')}",
        {"include": "upcoming"},
    )
    teams = payload.get("data")
    if not isinstance(teams, list):
        raise SportsAPIError("Sportmonks returned no team list.")

    wanted = clean_name.casefold()
    exact_matches = [
        team
        for team in teams
        if isinstance(team, dict)
        and str(team.get("name", "")).casefold() == wanted
    ]
    candidates = exact_matches or [
        team for team in teams if isinstance(team, dict)
    ]
    if not candidates:
        _set_cached(cache_key, None, TEAM_CACHE_TTL_SECONDS)
        return None

    upcoming = candidates[0].get("upcoming")
    if not isinstance(upcoming, list) or not upcoming:
        _set_cached(cache_key, None, TEAM_CACHE_TTL_SECONDS)
        return None

    upcoming.sort(
        key=lambda fixture: str(
            fixture.get("starting_at_timestamp", "")
        )
    )
    fixture_id = upcoming[0].get("id")
    if not isinstance(fixture_id, int):
        raise SportsAPIError("Sportmonks returned an invalid upcoming fixture.")

    fixture = get_fixture_by_id(fixture_id)
    _set_cached(cache_key, fixture, TEAM_CACHE_TTL_SECONDS)
    return fixture


def _normalize_odds(
    fixture_id: int,
    payload: Dict[str, Any],
) -> List[Dict[str, Any]]:
    data = payload.get("data")
    if not isinstance(data, list):
        raise SportsAPIError("Sportmonks returned no odds list.")

    grouped: Dict[int, Dict[str, Any]] = {}
    for odd in data:
        if not isinstance(odd, dict):
            continue
        if odd.get("market_id") != 1:
            continue
        bookmaker = odd.get("bookmaker")
        if not isinstance(bookmaker, dict):
            continue
        bookmaker_id = bookmaker.get("id")
        label = odd.get("label")
        value = odd.get("value")
        if not isinstance(bookmaker_id, int) or label not in (
            "Home",
            "Draw",
            "Away",
        ):
            continue
        try:
            decimal_value = float(value)
        except (TypeError, ValueError):
            continue

        entry = grouped.setdefault(
            bookmaker_id,
            {
                "fixture_id": fixture_id,
                "bookmaker_id": bookmaker_id,
                "bookmaker": bookmaker.get("name") or "",
                "home_win": None,
                "draw": None,
                "away_win": None,
                "updated_at": odd.get("latest_bookmaker_update") or "",
            },
        )
        if label == "Home":
            entry["home_win"] = decimal_value
        elif label == "Draw":
            entry["draw"] = decimal_value
        else:
            entry["away_win"] = decimal_value

    return [
        entry
        for entry in grouped.values()
        if entry["home_win"] is not None
        and entry["draw"] is not None
        and entry["away_win"] is not None
    ]


def get_odds_for_fixture(fixture_id: int) -> List[Dict[str, Any]]:
    """Return complete 1X2 odds grouped by bookmaker."""
    if fixture_id <= 0:
        raise ValueError("fixture_id must be a positive integer.")

    cache_key = f"odds:{fixture_id}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    payload = _request(
        f"odds/pre-match/fixtures/{fixture_id}",
        {
            "include": "market;bookmaker",
            "filters": "markets:1",
        },
    )
    odds = _normalize_odds(fixture_id, payload)
    _set_cached(cache_key, odds, ODDS_CACHE_TTL_SECONDS)
    return odds


def filter_matches_by_league(
    matches: List[Dict[str, Any]],
    league: Optional[str],
) -> List[Dict[str, Any]]:
    """Filter normalized matches by a case-insensitive league name."""
    if not league:
        return matches
    wanted = league.strip().casefold()
    return [
        match
        for match in matches
        if wanted in str(match.get("league", "")).casefold()
    ]