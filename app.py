from fastapi import FastAPI

from api.chat import router as chat_router
from api.documents import router as documents_router
from core.config import settings


app = FastAPI(title=settings.app_name)

app.include_router(chat_router)
app.include_router(documents_router)


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "application": settings.app_name,
        "scope": "backend only",
    }