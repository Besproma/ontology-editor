from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.agent_service import run_agent

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default-thread"

class ChatResponse(BaseModel):
    reply: str

@router.post("/chat", response_model=ChatResponse)
def chat_with_agent(request: ChatRequest):
    try:
        reply = run_agent(request.message, request.thread_id)
        return {"reply": reply}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
