"""Core Zendek chat service for the backend."""

import os
from pathlib import Path
from typing import Dict, Optional, Sequence

from dotenv import load_dotenv
from groq import Groq

load_dotenv(Path(__file__).resolve().with_name(".env"))

DEFAULT_SYSTEM_PROMPT = (
    "Every answer must be in English! "
    "You are Zendek, a warm and professional customer-support assistant for an "
    "iGaming platform. Give clear, empathetic, accurate answers. Never claim to "
    "have checked an account, offer a bonus, or take an action unless that "
    "information is provided by the application. Do not guarantee gambling "
    "outcomes or encourage chasing losses. If a request involves account-specific "
    "information you do not have, say so and direct the player to support."
)

MODEL = os.getenv("GROQ_MODEL", "allam-2-7b")

_client = None


def _get_client() -> Groq:
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is missing. Add it to backend/.env or set it "
                "in the environment."
            )
        _client = Groq(api_key=api_key)
    return _client


def chat(
    user_prompt: str,
    conversation_history: Optional[Sequence[Dict[str, str]]] = None,
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
) -> str:
    """Return Zendek's reply to a user prompt, optionally including chat history."""
    if not user_prompt.strip():
        raise ValueError("user_prompt must not be empty.")
    if not system_prompt.strip():
        raise ValueError("system_prompt must not be empty.")

    messages = [{"role": "system", "content": system_prompt}]
    for message in conversation_history or ():
        role = message.get("role")
        content = message.get("content")
        if role not in ("user", "assistant") or not content or not content.strip():
            raise ValueError(
                "Conversation history must contain non-empty user or assistant messages."
            )
        messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_prompt})

    response = _get_client().chat.completions.create(
        model=MODEL,
        messages=messages,
    )
    reply = response.choices[0].message.content
    if reply is None:
        raise RuntimeError("The model returned an empty response.")
    return reply
