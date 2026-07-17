"""Shared FastAPI dependencies: DB sessions, repositories, and current-user auth."""
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import TokenError, decode_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.repository_repository import AnalysisJobRepository, RepositoryRepository
from app.repositories.user_repository import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

DbSession = Annotated[AsyncSession, Depends(get_db)]


def get_user_repository(db: DbSession) -> UserRepository:
    return UserRepository(db)


def get_repository_repository(db: DbSession) -> RepositoryRepository:
    return RepositoryRepository(db)


def get_analysis_job_repository(db: DbSession) -> AnalysisJobRepository:
    return AnalysisJobRepository(db)


async def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_exception

    try:
        user_id = decode_token(token, expected_type="access")
    except TokenError as exc:
        raise credentials_exception from exc

    user = await user_repository.get(user_id)
    if user is None or not user.is_active:
        raise credentials_exception
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
