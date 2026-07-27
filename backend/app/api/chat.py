from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.prompts.chat_system_prompt import CA_CHAT_SYSTEM_PROMPT

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[str]


@router.post("/", response_model=ChatResponse)
def ask(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        from app.rag.retriever import retrieve, format_context
        from app.config import settings
        from anthropic import Anthropic
    except ImportError as e:
        raise HTTPException(
            status_code=503,
            detail=(
                "Chat requires chromadb, sentence-transformers, and anthropic to be "
                f"installed (`pip install -r requirements.txt`): {e}"
            ),
        ) from e

    if not settings.ANTHROPIC_API_KEY:
        raise HTTPException(status_code=503, detail="ANTHROPIC_API_KEY is not configured")

    chunks = retrieve(request.question, k=4)
    context = format_context(chunks)

    client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    message = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=1024,
        system=CA_CHAT_SYSTEM_PROMPT.format(context=context),
        messages=[{"role": "user", "content": request.question}],
    )
    answer = "".join(
        block.text for block in message.content if getattr(block, "type", None) == "text"
    ).strip()

    return ChatResponse(answer=answer, sources=sorted({c.source for c in chunks}))
