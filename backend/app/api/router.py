"""Aggregates all versioned API routers into a single router."""
from fastapi import APIRouter

from app.api.routes import auth, chat, repositories

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(repositories.router)
api_router.include_router(chat.router)
