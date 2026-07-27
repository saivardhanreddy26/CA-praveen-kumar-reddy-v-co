from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.api.clients import router as clients_router
from app.api.documents import router as documents_router
from app.api.engagements import router as engagements_router
from app.api.tax import router as tax_router
from app.api.chat import router as chat_router

app = FastAPI(title="AI CA Firm")

app.include_router(auth_router)
app.include_router(clients_router)
app.include_router(documents_router)
app.include_router(engagements_router)
app.include_router(tax_router)
app.include_router(chat_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
