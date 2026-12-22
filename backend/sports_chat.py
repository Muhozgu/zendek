"""Sports intent routing and live-data context for the Zendek chat."""

import json
import re
from datetime import date
from typing import Any, Dict, List, Optional, Sequence

from sports import (
    date_for_timezone,
    filter_matches_by_league,
    get_matches_for_date,
    get_next_match_for_team,
    get_odds_for_fixture,
)
from zendek import chat

SPORTS_SYSTEM_PROMPT = """You are Maya, Zendek's customer-support specialist.

Use only the live sports data supplied in the application context. Never invent,
assume, or calculate a match, team, kickoff time, bookmaker, or odds value.

For fixture requests, answer concisely with the league, teams, and kickoff time.
For odds requests, present the home win, draw, and away win decimal odds from
the supplied bookmaker. Include the bookmaker and update time when available.

Do not predict winners, recommend bets, or encourage gambling. If the supplied
data is missing or incomplete, say so honestly and ask for clarification when
needed.
"""

ODDS_WORDS = ("odds", "price", "betting price")
FIXTURE_WORDS = (
    "match",
    "fixture",
    "game",
    "played",
    "playing",
    "championship",
    "league",
)


def _is_sports_request(message: str) -> bool:
    text = message.casefold()
    return any(word in text for word in ODDS_WORDS) or any(
        word in text for word in FIXTURE_WORDS
    )


def _extract_league(
    message: str,
    matches: Sequence[Dict[str, Any]],
) -> Optional[str]:
    text = message.casefold()
    for match in matches:
        league = str(match.get("league", "")).strip()
        if league and league.casefold() in text:
            return league
    return None


def _extract_team_name(message: str) -> Optional[str]:
    text = message.strip()
    patterns = (
        r"(.+?)['’]s\s+(?:next|upcoming)\s+(?:match|fixture|game)\b",
        r"(?:next|upcoming)\s+(?:match|fixture|game)\s+(?:for|of)\s+(.+?)\b",
        r"\b(.+?)\s+(?:next|upcoming)\s+(?:match|fixture|game)\b",
    )
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            team = match.group(1).strip(" ?.,")
            team = re.sub(
                r"^(?:what|when|where|who|tell me|check|find|show me|"
                r"can you tell me|could you tell me)\s+",
                "",
                team,
                flags=re.IGNORECASE,
            )
            if team:
                return team
    return None


def _ordinal_index(message: str) -> Optional[int]:
    text = message.casefold()
    if re.search(r"\b(last|final)\b", text):
        return -1
    for word, index in (
        ("first", 0),
        ("second", 1),
        ("third", 2),
        ("fourth", 3),
        ("fifth", 4),
    ):
        if re.search(rf"\b{word}\b", text):
            return index
    match = re.search(r"\b([1-5])(st|nd|rd|th)?\b", text)
    if match:
        return int(match.group(1)) - 1
    return None


def _select_fixture(
    message: str,
    matches: Sequence[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    if not matches:
        return None

    text = message.casefold()
    team_candidates = []
    for match in matches:
        home = str(match.get("home_team", "")).casefold()
        away = str(match.get("away_team", "")).casefold()
        if (home and home in text) or (away and away in text):
            team_candidates.append(match)
    if len(team_candidates) == 1:
        return team_candidates[0]

    ordinal = _ordinal_index(text)
    if ordinal is not None:
        if ordinal == -1:
            return matches[-1]
        if ordinal < len(matches):
            return matches[ordinal]

    if len(matches) == 1:
        return matches[0]
    return None


def _sports_context(
    request_type: str,
    requested_date: date,
    timezone: str,
    matches: Sequence[Dict[str, Any]],
    fixture: Optional[Dict[str, Any]] = None,
    odds: Optional[List[Dict[str, Any]]] = None,
) -> str:
    context: Dict[str, Any] = {
        "request_type": request_type,
        "date": requested_date.isoformat(),
        "timezone": timezone,
        "matches": list(matches),
    }
    if fixture is not None:
        context["selected_fixture"] = fixture
    if odds is not None:
        context["odds"] = odds
    return json.dumps(context, ensure_ascii=False)


def get_sports_reply(
    message: str,
    conversation_history: Optional[Sequence[Dict[str, str]]] = None,
    timezone: str = "UTC",
) -> Optional[str]:
    """Return a live sports reply, or None when this is not a sports request."""
    if not _is_sports_request(message):
        return None

    requested_date = date_for_timezone(timezone)
    next_match_request = bool(
        re.search(
            r"\b(?:next|upcoming)\b",
            message,
            flags=re.IGNORECASE,
        )
    )
    if next_match_request:
        team_name = _extract_team_name(message)
        if team_name is None:
            context = _sports_context(
                "next_match_clarification",
                requested_date,
                timezone,
                [],
            )
        else:
            fixture = get_next_match_for_team(team_name)
            context = _sports_context(
                "next_match",
                requested_date,
                timezone,
                [fixture] if fixture else [],
                fixture=fixture,
            )
        prompt = (
            "Use the following application-provided live sports data:\n"
            f"{context}\n\n"
            "Answer the user's latest request. If request_type is "
            "next_match_clarification, ask which team they mean."
        )
        return chat(
            message,
            conversation_history=conversation_history,
            system_prompt=f"{SPORTS_SYSTEM_PROMPT}\n\n{prompt}",
        )

    matches = get_matches_for_date(requested_date, timezone)
    league = _extract_league(message, matches)
    filtered_matches = filter_matches_by_league(matches, league)

    wants_odds = any(word in message.casefold() for word in ODDS_WORDS)
    if wants_odds:
        fixture = _select_fixture(message, filtered_matches)
        if fixture is None:
            context = _sports_context(
                "odds_clarification",
                requested_date,
                timezone,
                filtered_matches,
            )
        else:
            odds = get_odds_for_fixture(int(fixture["fixture_id"]))
            context = _sports_context(
                "odds",
                requested_date,
                timezone,
                filtered_matches,
                fixture=fixture,
                odds=odds,
            )
    else:
        context = _sports_context(
            "fixtures",
            requested_date,
            timezone,
            filtered_matches,
        )

    prompt = (
        "Use the following application-provided live sports data:\n"
        f"{context}\n\n"
        "Answer the user's latest request. If request_type is "
        "odds_clarification, ask which listed match they mean."
    )
    return chat(
        message,
        conversation_history=conversation_history,
        system_prompt=f"{SPORTS_SYSTEM_PROMPT}\n\n{prompt}",
    )
