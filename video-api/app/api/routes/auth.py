import uuid
import structlog
from fastapi import HTTPException, Request, Response, Depends, APIRouter, Query, status, Cookie
from sqlalchemy import or_, select
from datetime import timedelta
# from jose import jwt
# from jose.exceptions import JWTError
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
import secrets

from app.dependencies import get_db, verify_csrf
from app.models import User
from app.core.database import AsyncSession
from app.schemas import user_schema, auth_schema
from app.core.security import hash_password, verify_password, set_auth_cookies, clear_auth_cookies, decode_token
# from app.core.jwt_config import create_access_token, create_refresh_token
from app.core.config import get_settings

# Import the same Structlog interface wherever needed.
logger = structlog.get_logger(__name__)


settings = get_settings()

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/signup", status_code=status.HTTP_201_CREATED)  # response_model=auth_schema.UserOutWithToken, 
async def register(
    response: Response,
    new_user_data: user_schema.UserCreate,
    session: AsyncSession = Depends(get_db)
):
    logger.info(
        "user_registration_started",
        # don't log Personally Identifiable Information (PII)
    )

    email = str(new_user_data.email).strip().lower()
    username = new_user_data.username.strip()

    # Check if user already exists
    existing_user = (
        await session.execute(
            select(User).where(or_(User.email == email, User.username == username))
        )
    ).scalar_one_or_none()

    if existing_user:
        logger.warning("user_registration_rejected", reason="account_already_exists",)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email or username already registered!")

    new_user = User(
        email = email,
        username = username,
        hashed_password = await hash_password(new_user_data.password)
    )
    session.add(new_user)

    try:
        await session.commit()
        # await session.refresh(new_user)
        logger.info("user_registration_completed") #, user_id=new_user.id,)
        
    except IntegrityError:  # race on the unique email index
        await session.rollback()
        logger.warning("user_registration_rejected", reason="database_integrity_error",)

        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email or username already registered!")
    await session.refresh(new_user)

    set_auth_cookies(response, str(new_user.id))

    """
        await session.commit()
        await session.refresh(new_user)
        # Create JWT
        access_token = create_access_token(
            data = {"sub": str(new_user.id)},
            expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
        )
        
        refresh_token = create_refresh_token(
            data = {"sub": str(new_user.id)},
            expires_delta = timedelta(days=settings.refresh_token_expire_days)
        )
    except (JWTError, SQLAlchemyError, Exception) as e:
        # Delete created user or undo any changes if JWT creation fails
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed, please try again!"
        )
    
    # Send both access and refresh token as cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=True,              # Set to True in production with HTTPS
        # samesite="strict",        # or 'lax', depending on your frontend/backend separation
        samesite="none",
        path="/"                # Limit access to only the refresh-token route
    )
    
    # samesite="strict", is NOT practical if your frontend and backend are on different subdomains.
    # SameSite=Strict is the most secure if your frontend & backend are on the same origin.
    # SameSite=None is required for true cross-origin cookie usage.
    
    # 29.11.2026
    # SameSite=None isn't needed. Browser and API share one origin through NGINX,
    # so use SameSite=Lax (or Strict for the refresh cookie).
    # None is the weakest setting and makes CSRF protection your only defense.

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,              # Set to True in production with HTTPS
        # samesite="strict",        # or 'lax', depending on your frontend/backend separation
        samesite="none",
        path="/"    # Limit access to only the refresh-token route
    )

    # CSRF cookie for added CSRF protection
    csrf_token = secrets.token_urlsafe(32)

    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,  # Must be readable by JS
        secure=True,
        # samesite="strict",
        samesite="none",
    )
    """
    # Frontend must send this in a custom header on requests:
    # e.g., X-CSRF-Token: <csrf_token>


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT)  # , response_model=auth_schema.UserLogin
async def login(
    response: Response,
    # form_data: OAuth2PasswordRequestForm = Depends(), # not using form data
    login_data: auth_schema.LoginInput,
    session: AsyncSession = Depends(get_db)
):
    identifier = login_data.identifier.strip() # either email or username
    
    user = (await session.execute(select(User).where(
        (User.email == identifier) | (User.username == identifier)
    ))).scalar_one_or_none()

    valid, new_hash = await verify_password(login_data.password, user.hashed_password if user else None)
    
    if not user or not valid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid username/email or password")
    
    if new_hash:  # silently upgrades old bcrypt hashes to argon2
        user.hashed_password = new_hash
        await session.commit()

    set_auth_cookies(response, str(user.id))

    """    
    try:
        access_token = create_access_token(
            data = {"sub": str(user.id)},
            expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
        )
        refresh_token = create_refresh_token(
            data = {"sub": str(user.id)},
            expires_delta = timedelta(days=settings.refresh_token_expire_days)
        )
    except (JWTError, Exception) as e:
        raise HTTPException(status_code=500, detail="Login failed, Please try again!")

    # Send both access and refresh token as cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=True,              # Set to True in production with HTTPS
        # samesite="strict",        # or 'lax', depending on your frontend/backend separation
        samesite="none",
        path="/"
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,              # Set to True in production with HTTPS
        # samesite="strict",        # or 'lax', depending on your frontend/backend separation
        samesite="none",
        path="/" # Limit access to only the refresh-token route. 
                # Though, "api/auth/refresh-token" was making refresh_token undefined in next.js
    )

    # CSRF cookie for added CSRF protection
    csrf_token = secrets.token_urlsafe(32)

    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,  # Must be readable by JS
        secure=True,
        # samesite="strict"
        samesite="none"
    )
    """

    # Frontend must send this in a custom header on requests:
    # e.g., X-CSRF-Token: <csrf_token>


@router.post("/refresh-token", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(verify_csrf)]) # response_model=auth_schema.TokenSchema, 
async def refresh_token(
    response: Response,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    # print("COOKIE: ", request.cookies)
    token = request.cookies.get("refresh_token")
    payload = decode_token(token, "refresh") if token else None
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
    
    try:
        user_id = uuid.UUID(payload["sub"])
    except ValueError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
    
    user = (await session.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")

    set_auth_cookies(response, str(user.id))    # rotates access, refresh and CSRF
    

@router.post('/logout', status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(verify_csrf)])
def logout(response: Response):
    # response.delete_cookie(key='access_token', httponly=True, secure=True, samesite='none')
    # response.delete_cookie(key='refresh_token', httponly=True, secure=True, samesite='none') #, path='/refresh_token')
    # response.delete_cookie(key='csrf_token', httponly=False, secure=True, samesite='none')
    clear_auth_cookies(response)
