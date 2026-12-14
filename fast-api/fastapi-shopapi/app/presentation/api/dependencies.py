# app/presentation/api/dependencies.py
"""Composition root: aquí, y solo aquí, se conectan las implementaciones
concretas (SQLAlchemy, bcrypt, JWT...) con los casos de uso que dependen de
sus interfaces. Los routers no instancian nada directamente."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.application.use_cases.auth.confirm_password_reset import ConfirmPasswordResetUseCase
from app.application.use_cases.auth.login import LoginUseCase
from app.application.use_cases.auth.register_user import RegisterUserUseCase
from app.application.use_cases.auth.request_password_reset import RequestPasswordResetUseCase
from app.application.use_cases.categories.create_category import CreateCategoryUseCase
from app.application.use_cases.categories.delete_category import DeleteCategoryUseCase
from app.application.use_cases.categories.get_category import GetCategoryUseCase
from app.application.use_cases.categories.get_category_stats import GetCategoryStatsUseCase
from app.application.use_cases.categories.list_categories import ListCategoriesUseCase
from app.application.use_cases.categories.list_category_products import (
    ListCategoryProductsUseCase,
)
from app.application.use_cases.categories.replace_category import ReplaceCategoryUseCase
from app.application.use_cases.categories.update_category import UpdateCategoryUseCase
from app.domain.entities.user import User
from app.domain.exceptions import InvalidTokenError
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.repositories.password_reset_repository import PasswordResetRepository
from app.domain.repositories.product_repository import ProductRepository
from app.domain.repositories.user_repository import UserRepository
from app.domain.services.email_sender import EmailSender
from app.domain.services.password_hasher import PasswordHasher
from app.domain.services.token_service import TokenService
from app.infrastructure.config import settings
from app.infrastructure.db.database import get_db
from app.infrastructure.email.console_smtp_email_sender import ConsoleSmtpEmailSender
from app.infrastructure.persistence.category_repository_impl import SqlAlchemyCategoryRepository
from app.infrastructure.persistence.password_reset_repository_impl import (
    SqlAlchemyPasswordResetRepository,
)
from app.infrastructure.persistence.product_repository_impl import SqlAlchemyProductRepository
from app.infrastructure.persistence.user_repository_impl import SqlAlchemyUserRepository
from app.infrastructure.security.bcrypt_password_hasher import BcryptPasswordHasher
from app.infrastructure.security.jose_token_service import JoseTokenService

__all__ = ["get_db"]

# ── Servicios (sin estado por-request, se pueden instanciar una sola vez) ──

_password_hasher = BcryptPasswordHasher()
_token_service = JoseTokenService()
_email_sender = ConsoleSmtpEmailSender()
_bearer_scheme = HTTPBearer(auto_error=False)


def get_password_hasher() -> PasswordHasher:
    return _password_hasher


def get_token_service() -> TokenService:
    return _token_service


def get_email_sender() -> EmailSender:
    return _email_sender


# ── Repositorios (dependen de la sesión de BD, una por request) ───────────


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return SqlAlchemyUserRepository(db)


def get_password_reset_repository(db: Session = Depends(get_db)) -> PasswordResetRepository:
    return SqlAlchemyPasswordResetRepository(db)


def get_category_repository(db: Session = Depends(get_db)) -> CategoryRepository:
    return SqlAlchemyCategoryRepository(db)


def get_product_repository(db: Session = Depends(get_db)) -> ProductRepository:
    return SqlAlchemyProductRepository(db)


# ── Permisos / Auth ──────────────────────────────────────────────────────


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    users: UserRepository = Depends(get_user_repository),
    tokens: TokenService = Depends(get_token_service),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales de autenticación no proporcionadas",
        )

    try:
        payload = tokens.decode(credentials.credentials)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
        ) from exc

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tipo de token inválido",
        )

    sub = payload.get("sub")
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sin sujeto",
        )

    user = users.get_by_id(int(sub))
    if user is None or not getattr(user, "is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo",
        )

    return user


def staff_write_or_read(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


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


def get_list_categories_use_case(
    categories: CategoryRepository = Depends(get_category_repository),
    products: ProductRepository = Depends(get_product_repository),
) -> ListCategoriesUseCase:
    return ListCategoriesUseCase(categories, products)


def get_create_category_use_case(
    categories: CategoryRepository = Depends(get_category_repository),
) -> CreateCategoryUseCase:
    return CreateCategoryUseCase(categories)


def get_category_stats_use_case(
    categories: CategoryRepository = Depends(get_category_repository),
    products: ProductRepository = Depends(get_product_repository),
) -> GetCategoryStatsUseCase:
    return GetCategoryStatsUseCase(categories, products)


def get_get_category_use_case(
    categories: CategoryRepository = Depends(get_category_repository),
    products: ProductRepository = Depends(get_product_repository),
) -> GetCategoryUseCase:
    return GetCategoryUseCase(categories, products)


def get_update_category_use_case(
    categories: CategoryRepository = Depends(get_category_repository),
    products: ProductRepository = Depends(get_product_repository),
) -> UpdateCategoryUseCase:
    return UpdateCategoryUseCase(categories, products)


def get_replace_category_use_case(
    categories: CategoryRepository = Depends(get_category_repository),
    products: ProductRepository = Depends(get_product_repository),
) -> ReplaceCategoryUseCase:
    return ReplaceCategoryUseCase(categories, products)


def get_delete_category_use_case(
    categories: CategoryRepository = Depends(get_category_repository),
) -> DeleteCategoryUseCase:
    return DeleteCategoryUseCase(categories)


def get_list_category_products_use_case(
    categories: CategoryRepository = Depends(get_category_repository),
    products: ProductRepository = Depends(get_product_repository),
) -> ListCategoryProductsUseCase:
    return ListCategoryProductsUseCase(categories, products)