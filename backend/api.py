import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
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
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    reply: str

@app.post("/api/chat", response_model=ChatResponse)
def send_chat_message(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        from fastapi import HTTPException

        raise HTTPException(status_code=422, detail="Message must not be empty.")

    return ChatResponse(reply=chat(message))