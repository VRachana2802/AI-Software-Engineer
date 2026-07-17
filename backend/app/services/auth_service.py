"""Business logic for user registration, login, and token refresh."""
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
    TokenError,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse

logger = get_logger(__name__)


class AuthError(Exception):
    """Raised for any user-facing authentication failure."""


class AuthService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    async def register(self, payload: RegisterRequest) -> User:
        existing = await self.user_repository.get_by_email(payload.email)
        if existing is not None:
            raise AuthError("An account with this email already exists")

        user = User(
            email=payload.email,
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name,
        )
        user = await self.user_repository.add(user)
        await self.user_repository.commit()
        logger.info("Registered new user %s", user.id)
        return user

    async def authenticate(self, payload: LoginRequest) -> User:
        user = await self.user_repository.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise AuthError("Invalid email or password")
        if not user.is_active:
            raise AuthError("This account has been deactivated")
        return user

    def issue_tokens(self, user: User) -> TokenResponse:
        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            user_id = decode_token(refresh_token, expected_type="refresh")
        except TokenError as exc:
            raise AuthError(str(exc)) from exc

        user = await self.user_repository.get(user_id)
        if user is None or not user.is_active:
            raise AuthError("User no longer exists or is inactive")

        return self.issue_tokens(user)
