from fastapi import APIRouter

from app.api import audit_logs, auth, events, news, public, roles, squads, uploads, users, vk

api_router = APIRouter(prefix="/api")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(roles.router)
api_router.include_router(news.router)
api_router.include_router(events.router)
api_router.include_router(squads.router)
api_router.include_router(uploads.router)
api_router.include_router(vk.router)
api_router.include_router(audit_logs.router)
api_router.include_router(public.router)
