from fastapi import FastAPI
from pydantic import BaseModel, Field
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from zendek import chat

app = FastAPI()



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


frontend_directory = Path(__file__).resolve().parent.parent / "frontend"
app.mount(
    "/",
    StaticFiles(directory=str(frontend_directory), html=True),
    name="frontend",
)