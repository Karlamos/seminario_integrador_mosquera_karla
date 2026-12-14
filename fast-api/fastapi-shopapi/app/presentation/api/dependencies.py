# app/presentation/api/dependencies.py
"""Composition root: aquí, y solo aquí, se conectan las implementaciones
concretas (SQLAlchemy, bcrypt, JWT...) con los casos de uso que dependen de
sus interfaces. Los routers no instancian nada directamente."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.application.use_cases.auth.login import LoginUseCase
from app.application.use_cases.auth.register_user import RegisterUserUseCase
from app.domain.repositories.user_repository import UserRepository
from app.domain.services.password_hasher import PasswordHasher
from app.domain.services.token_service import TokenService
from app.infrastructure.db.database import get_db
from app.infrastructure.persistence.user_repository_impl import SqlAlchemyUserRepository
from app.infrastructure.security.bcrypt_password_hasher import BcryptPasswordHasher
from app.infrastructure.security.jose_token_service import JoseTokenService
from app.application.use_cases.auth.confirm_password_reset import ConfirmPasswordResetUseCase
from app.application.use_cases.auth.request_password_reset import RequestPasswordResetUseCase
from app.domain.repositories.password_reset_repository import PasswordResetRepository
from app.domain.services.email_sender import EmailSender
from app.infrastructure.config import settings
from app.infrastructure.email.console_smtp_email_sender import ConsoleSmtpEmailSender
from app.infrastructure.persistence.password_reset_repository_impl import (
    SqlAlchemyPasswordResetRepository,
)

__all__ = ["get_db"]

# ── Servicios (sin estado por-request, se pueden instanciar una sola vez) ──

_password_hasher = BcryptPasswordHasher()
_token_service = JoseTokenService()


def get_password_hasher() -> PasswordHasher:
    return _password_hasher


def get_token_service() -> TokenService:
    return _token_service


# ── Repositorios (dependen de la sesión de BD, una por request) ───────────


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return SqlAlchemyUserRepository(db)


# ── Casos de uso ────────────────────────────────────────────────────────


def get_register_use_case(
    users: UserRepository = Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
    tokens: TokenService = Depends(get_token_service),
) -> RegisterUserUseCase:
    return RegisterUserUseCase(users, hasher, tokens)


def get_login_use_case(
    users: UserRepository = Depends(get_user_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
    tokens: TokenService = Depends(get_token_service),
) -> LoginUseCase:
    return LoginUseCase(users, hasher, tokens)

    _email_sender = ConsoleSmtpEmailSender()


def get_email_sender() -> EmailSender:
    return _email_sender


def get_password_reset_repository(db: Session = Depends(get_db)) -> PasswordResetRepository:
    return SqlAlchemyPasswordResetRepository(db)


def get_request_password_reset_use_case(
    users: UserRepository = Depends(get_user_repository),
    reset_tokens: PasswordResetRepository = Depends(get_password_reset_repository),
) -> RequestPasswordResetUseCase:
    return RequestPasswordResetUseCase(
        users, reset_tokens, frontend_url=settings.FRONTEND_URL, debug=settings.debug
    )


def get_confirm_password_reset_use_case(
    users: UserRepository = Depends(get_user_repository),
    reset_tokens: PasswordResetRepository = Depends(get_password_reset_repository),
    hasher: PasswordHasher = Depends(get_password_hasher),
) -> ConfirmPasswordResetUseCase:
    return ConfirmPasswordResetUseCase(users, reset_tokens, hasher)