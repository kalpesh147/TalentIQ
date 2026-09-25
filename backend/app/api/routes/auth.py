from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

DbSession = Annotated[AsyncSession, Depends(get_db)]

# Verified against when the email is unknown, so an unknown email and a wrong
# password take the same time and reveal nothing about which accounts exist.
_DUMMY_HASH = hash_password("dummy-password-for-timing")


def _invalid_login() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect email or password",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _token_for(user: User) -> str:
    return create_access_token(str(user.id), user.role.value)


async def _authenticate(db: AsyncSession, email: str, password: str) -> User:
    result = await db.execute(select(User).where(User.email == email.strip().lower()))
    user = result.scalar_one_or_none()

    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise _invalid_login()
    if not verify_password(password, user.hashed_password):
        raise _invalid_login()
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="This account is disabled"
        )
    return user


@router.post(
    "/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED
)
async def register(payload: RegisterRequest, db: DbSession) -> TokenResponse:
    email = payload.email.strip().lower()

    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        # Two sign-ups with the same email at the same moment.
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from None
    await db.refresh(user)

    return TokenResponse(
        access_token=_token_for(user), user=UserOut.model_validate(user)
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: DbSession) -> TokenResponse:
    user = await _authenticate(db, payload.email, payload.password)
    return TokenResponse(
        access_token=_token_for(user), user=UserOut.model_validate(user)
    )


@router.post("/token", include_in_schema=True)
async def login_for_docs(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession
) -> dict:
    """Form-based login used by the Authorize button on /docs (username = email)."""
    user = await _authenticate(db, form.username, form.password)
    return {"access_token": _token_for(user), "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
async def me(current_user: CurrentUser) -> User:
    return current_user