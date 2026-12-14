# app/presentation/api/routers/auth.py
from fastapi import APIRouter, Depends, status

from app.application.use_cases.auth.confirm_password_reset import ConfirmPasswordResetUseCase
from app.application.use_cases.auth.login import LoginUseCase
from app.application.use_cases.auth.register_user import RegisterUserUseCase
from app.application.use_cases.auth.request_password_reset import RequestPasswordResetUseCase
from app.presentation.api.dependencies import (
    get_confirm_password_reset_use_case,
    get_login_use_case,
    get_register_use_case,
    get_request_password_reset_use_case,
)
from app.presentation.api.schemas.auth import (
    LoginIn,
    PasswordResetConfirmIn,
    PasswordResetRequestIn,
    RegisterIn,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _to_token_response(resultado) -> TokenResponse:
    return TokenResponse(
        access=resultado.access,
        refresh=resultado.refresh,
        user_id=resultado.user.id,
        username=resultado.user.username,
        email=resultado.user.email,
        is_staff=resultado.user.is_staff,
    )


@router.post("/register/", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterIn,
    use_case: RegisterUserUseCase = Depends(get_register_use_case),
) -> TokenResponse:
    resultado = use_case.execute(payload.username, payload.email, payload.password, payload.password2)
    return _to_token_response(resultado)


@router.post("/login/", response_model=TokenResponse)
def login(
    payload: LoginIn,
    use_case: LoginUseCase = Depends(get_login_use_case),
) -> TokenResponse:
    resultado = use_case.execute(payload.username, payload.password)
    return _to_token_response(resultado)


@router.post("/password-reset/")
def request_password_reset(
    payload: PasswordResetRequestIn,
    use_case: RequestPasswordResetUseCase = Depends(get_request_password_reset_use_case),
) -> dict:
    return use_case.execute(payload.email)


@router.post("/password-reset/confirm/")
def confirm_password_reset(
    payload: PasswordResetConfirmIn,
    use_case: ConfirmPasswordResetUseCase = Depends(get_confirm_password_reset_use_case),
) -> dict:
    return use_case.execute(payload.uid, payload.token, payload.new_password, payload.new_password2)