from typing import Annotated

from fastapi import Depends, FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.explanations import router as explanations_router
from app.api.matches import router as matches_router
from app.api.track_record import router as track_record_router
from app.core.config import get_settings
from app.db.session import get_session
from app.services.health_service import comprobar_dependencias

app = FastAPI(title="The Playbook")
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)
app.include_router(matches_router)
app.include_router(explanations_router)
app.include_router(track_record_router)


SessionDep = Annotated[AsyncSession, Depends(get_session)]


@app.get("/health")
async def health(response: Response, session: SessionDep) -> dict[str, str]:
    estado = await comprobar_dependencias(session)
    if estado["status"] != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return estado
