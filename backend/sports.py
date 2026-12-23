"""ESPN football data access and response normalization."""

import json
import os
import re
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().with_name(".env"))

DEFAULT_API_BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/soccer"
SEARCH_API_BASE_URL = "https://site.web.api.espn.com/apis/search/v2"
FIXTURE_CACHE_TTL_SECONDS = 300
ODDS_CACHE_TTL_SECONDS = 60
TEAM_CACHE_TTL_SECONDS = 3600

_cache: Dict[str, Tuple[float, Any]] = {}
_cache_lock = threading.Lock()


class SportsAPIError(RuntimeError):
    """A safe, user-facing ESPN API error."""


def _get_base_url() -> str:
    return os.getenv(
        "ESPN_API_BASE_URL", DEFAULT_API_BASE_URL
    ).rstrip("/")


def _request(url: str, params: Dict[str, Any]) -> Dict[str, Any]:
    query = urlencode(params)
    request_url = f"{url}?{query}" if query else url
    request = Request(
        request_url,
        headers={
            "Accept": "application/json",
            "User-Agent": "Zendek/1.0",
        },
    )

    try:
        with urlopen(request, timeout=15) as response:
            body = response.read().decode("utf-8")
    except HTTPError as error:
        if error.code == 404:
            message = "ESPN returned no data for this request."
        elif error.code == 429:
            message = "The ESPN request limit has been reached."
        else:
            message = f"ESPN request failed with HTTP status {error.code}."
        raise SportsAPIError(message) from error
    except URLError as error:
        raise SportsAPIError("Could not reach the ESPN API.") from error

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as error:
        raise SportsAPIError("ESPN returned invalid JSON.") from error

    if not isinstance(payload, dict):
        raise SportsAPIError("ESPN returned an unexpected response.")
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


def date_for_timezone(timezone_name: str) -> date:
    """Return today's date in the requested IANA timezone."""
    try:
        zone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as error:
        raise ValueError(f"Unknown timezone: {timezone_name}") from error
    return datetime.now(zone).date()


def _team_names(competition: Dict[str, Any]) -> Tuple[str, str]:
    home_team = ""
    away_team = ""
    competitors = competition.get("competitors")
    if not isinstance(competitors, list):
        return home_team, away_team

    for competitor in competitors:
        if not isinstance(competitor, dict):
            continue
        team = competitor.get("team")
        if not isinstance(team, dict):
            continue
        name = team.get("displayName") or team.get("name") or ""
        location = competitor.get("homeAway")
        if location == "home":
            home_team = str(name)
        elif location == "away":
            away_team = str(name)
    return home_team, away_team


def _league_id(event: Dict[str, Any]) -> Optional[int]:
    uid = str(event.get("uid") or "")
    match = re.search(r"~l:(\d+)", uid)
    if match:
        return int(match.group(1))
    league = event.get("league")
    if isinstance(league, dict):
        try:
            return int(league.get("id"))
        except (TypeError, ValueError):
            return None
    return None


def _normalize_event(event: Dict[str, Any]) -> Dict[str, Any]:
    competitions = event.get("competitions")
    if not isinstance(competitions, list) or not competitions:
        raise SportsAPIError("ESPN returned a fixture without competition data.")
    competition = competitions[0]
    if not isinstance(competition, dict):
        raise SportsAPIError("ESPN returned invalid competition data.")

    home_team, away_team = _team_names(competition)
    league = event.get("league")
    league_name = ""
    if isinstance(league, dict):
        league_name = str(league.get("name") or "")
    if not league_name:
        league_name = str(competition.get("altGameNote") or "")
    status = competition.get("status")
    status_type = status.get("type") if isinstance(status, dict) else None
    status_name = (
        status_type.get("description")
        if isinstance(status_type, dict)
        else None
    )

    try:
        fixture_id = int(event.get("id"))
    except (TypeError, ValueError) as error:
        raise SportsAPIError("ESPN returned an invalid fixture ID.") from error

    return {
        "fixture_id": fixture_id,
        "league_id": _league_id(event),
        "league": league_name,
        "home_team": home_team,
        "away_team": away_team,
        "kickoff_time": str(
            competition.get("date") or event.get("date") or ""
        ),
        "status": status_name or "Unknown",
        "has_odds": bool(
            competition.get("odds")
            or event.get("hasOdds")
            or event.get("odds")
        ),
    }


def _normalize_summary(payload: Dict[str, Any]) -> Dict[str, Any]:
    header = payload.get("header")
    if not isinstance(header, dict):
        raise SportsAPIError("ESPN returned no fixture header.")
    competitions = header.get("competitions")
    if not isinstance(competitions, list) or not competitions:
        raise SportsAPIError("ESPN returned no fixture competition.")
    competition = competitions[0]
    if not isinstance(competition, dict):
        raise SportsAPIError("ESPN returned invalid fixture competition.")

    home_team, away_team = _team_names(competition)
    league = header.get("league")
    league_name = ""
    league_id = None
    if isinstance(league, dict):
        league_name = str(league.get("name") or "")
        try:
            league_id = int(league.get("id"))
        except (TypeError, ValueError):
            league_id = None
    if not league_name:
        league_name = str(header.get("altGameNote") or "")

    status = competition.get("status")
    status_type = status.get("type") if isinstance(status, dict) else None
    status_name = (
        status_type.get("description")
        if isinstance(status_type, dict)
        else None
    )
    try:
        fixture_id = int(header.get("id"))
    except (TypeError, ValueError) as error:
        raise SportsAPIError("ESPN returned an invalid fixture ID.") from error

    return {
        "fixture_id": fixture_id,
        "league_id": league_id,
        "league": league_name,
        "home_team": home_team,
        "away_team": away_team,
        "kickoff_time": str(competition.get("date") or ""),
        "status": status_name or "Unknown",
        "has_odds": bool(payload.get("odds") or payload.get("hasOdds")),
    }


def _normalize_matches(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    events = payload.get("events")
    if not isinstance(events, list):
        raise SportsAPIError("ESPN returned no fixture list.")

    matches = []
    for event in events:
        if not isinstance(event, dict):
            continue
        try:
            matches.append(_normalize_event(event))
        except SportsAPIError:
            continue
    return matches


def get_matches_for_date(
    requested_date: date,
    timezone: str = "UTC",
) -> List[Dict[str, Any]]:
    """Return normalized fixtures for one date across ESPN soccer leagues."""
    if not isinstance(requested_date, date):
        raise TypeError("requested_date must be a datetime.date.")

    cache_key = f"fixtures:{requested_date.isoformat()}:{timezone}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    payload = _request(
        f"{_get_base_url()}/all/scoreboard",
        {"dates": requested_date.strftime("%Y%m%d")},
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
        f"{_get_base_url()}/all/summary",
        {"event": fixture_id},
    )
    fixture = _normalize_summary(payload)
    _set_cached(cache_key, fixture, FIXTURE_CACHE_TTL_SECONDS)
    return fixture


def _search_team(team_name: str) -> Optional[Dict[str, Any]]:
    payload = _request(
        SEARCH_API_BASE_URL,
        {
            "region": "us",
            "lang": "en",
            "query": team_name,
            "type": "team",
            "sport": "soccer",
            "limit": 10,
        },
    )
    results = payload.get("results")
    if not isinstance(results, list):
        return None

    wanted = team_name.casefold()
    candidates = []
    for result in results:
        if not isinstance(result, dict) or result.get("type") != "team":
            continue
        contents = result.get("contents")
        if not isinstance(contents, list):
            continue
        candidates.extend(
            content
            for content in contents
            if isinstance(content, dict)
        )

    exact = [
        candidate
        for candidate in candidates
        if str(candidate.get("displayName", "")).casefold() == wanted
    ]
    return (exact or candidates or [None])[0]


def get_next_match_for_team(team_name: str) -> Optional[Dict[str, Any]]:
    """Return the next upcoming fixture for a team."""
    clean_name = team_name.strip()
    if not clean_name:
        raise ValueError("team_name must not be empty.")

    cache_key = f"next-match:{clean_name.casefold()}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    team = _search_team(clean_name)
    if team is None:
        _set_cached(cache_key, None, TEAM_CACHE_TTL_SECONDS)
        return None

    wanted = str(team.get("displayName") or clean_name).casefold()
    today = datetime.now(timezone.utc).date()
    fixture = None
    for offset in range(61):
        requested_date = today + timedelta(days=offset)
        matches = get_matches_for_date(requested_date, "UTC")
        fixture = next(
            (
                match
                for match in matches
                if wanted
                in (
                    str(match.get("home_team", "")).casefold(),
                    str(match.get("away_team", "")).casefold(),
                )
            ),
            None,
        )
        if fixture is not None:
            break

    if fixture is None:
        _set_cached(cache_key, None, TEAM_CACHE_TTL_SECONDS)
        return None

    _set_cached(cache_key, fixture, TEAM_CACHE_TTL_SECONDS)
    return fixture


def _american_to_decimal(value: Any) -> Optional[float]:
    try:
        moneyline = float(value)
    except (TypeError, ValueError):
        return None
    if moneyline == 0:
        return None
    if moneyline > 0:
        return 1 + moneyline / 100
    return 1 + 100 / abs(moneyline)


def _normalize_odds(
    fixture_id: int,
    payload: Dict[str, Any],
) -> List[Dict[str, Any]]:
    odds_entries = payload.get("odds")
    if not isinstance(odds_entries, list):
        return []

    updated_at = ""
    meta = payload.get("meta")
    if isinstance(meta, dict):
        updated_at = str(meta.get("lastUpdatedAt") or "")

    normalized = []
    for odd in odds_entries:
        if not isinstance(odd, dict):
            continue
        provider = odd.get("provider")
        if not isinstance(provider, dict):
            continue
        try:
            bookmaker_id = int(provider.get("id"))
        except (TypeError, ValueError):
            continue

        home = odd.get("homeTeamOdds")
        away = odd.get("awayTeamOdds")
        draw = odd.get("drawOdds")
        if not all(isinstance(item, dict) for item in (home, away, draw)):
            continue
        home_win = _american_to_decimal(home.get("moneyLine"))
        draw_win = _american_to_decimal(draw.get("moneyLine"))
        away_win = _american_to_decimal(away.get("moneyLine"))
        if None in (home_win, draw_win, away_win):
            continue

        normalized.append(
            {
                "fixture_id": fixture_id,
                "bookmaker_id": bookmaker_id,
                "bookmaker": str(provider.get("name") or ""),
                "home_win": home_win,
                "draw": draw_win,
                "away_win": away_win,
                "updated_at": updated_at,
            }
        )
    return normalized


def get_odds_for_fixture(fixture_id: int) -> List[Dict[str, Any]]:
    """Return complete 1X2 odds grouped by bookmaker."""
    if fixture_id <= 0:
        raise ValueError("fixture_id must be a positive integer.")

    cache_key = f"odds:{fixture_id}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    payload = _request(
        f"{_get_base_url()}/all/summary",
        {"event": fixture_id},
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
