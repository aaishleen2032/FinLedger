import secrets

import bcrypt
from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request, Response
from sqlalchemy import delete, func, select

from config import DEMO
from models import Account, Budget, SessionToken, User
from schemas.auth import (
    ChangePassword,
    DeleteAccount,
    Login,
    Preferences,
    Profile,
    PublicUser,
    SignupInput,
)
from services.profile import available, avatar_bytes, delete_account, verify
from utils.security import (
    DB,
    SECURE,
    Viewer,
    Writer,
    current,
    digest,
    hash_password,
    issue,
    now,
)
from utils.throttle import throttle

router = APIRouter(
    prefix="/auth", tags=["Authentication"], dependencies=[Depends(throttle)]
)
DUMMY = hash_password("invalid account").encode()


def lookup(db, email):
    return db.scalar(
        select(User).where(func.lower(User.email) == email.lower()).with_for_update()
    )


def public_profile(db, user):
    result = PublicUser.model_validate(user)
    if user.demo:
        result.demo_month = db.scalar(
            select(func.max(Budget.month)).where(Budget.user_id == user.id)
        )
    return result


@router.post("/signup", response_model=PublicUser, status_code=201)
def signup(user_data: SignupInput, db: DB, response: Response):
    if lookup(db, user_data.email):
        raise HTTPException(409, "Email already registered")
    username = user_data.username or "member_" + secrets.token_hex(6)
    available(db, username)
    user = User(
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        username=username,
        email=user_data.email.lower(),
        hashed_password=hash_password(user_data.password),
    )
    db.add(user)
    db.flush()
    db.add(Account(user_id=user.id, name="Primary", kind="Bank", opening=0))
    return issue(db, user, response)


@router.post("/login", response_model=PublicUser)
def login(data: Login, db: DB, response: Response):
    user = lookup(db, data.email)
    expected = user.hashed_password.encode() if user and not user.demo else DUMMY
    if not bcrypt.checkpw(data.password.encode(), expected) or not user or user.demo:
        raise HTTPException(401, "Incorrect email or password")
    return issue(db, user, response)


@router.post("/demo", response_model=PublicUser)
def demo(db: DB, response: Response):
    user = db.scalar(select(User).where(User.demo)) if DEMO else None
    if not user:
        raise HTTPException(404, "Demo unavailable. Enable and seed the demo first.")
    issue(db, user, response)
    return public_profile(db, user)


@router.get("/session", response_model=PublicUser | None)
def session(request: Request, db: DB):
    if "access" not in request.cookies and "refresh" not in request.cookies:
        return None
    return public_profile(db, current(request, db))


@router.get("/me", response_model=PublicUser)
def profile(user: Viewer, db: DB):
    return public_profile(db, user)


@router.put("/me", response_model=PublicUser)
def update(data: Profile, db: DB, user: Writer):
    db.refresh(user, with_for_update=True)
    if data.username and data.username != user.username:
        verify(user, data.current)
        available(db, data.username)
        user.username = data.username
    user.first_name = data.first_name
    if "last_name" in data.model_fields_set:
        user.last_name = data.last_name
    if "bio" in data.model_fields_set:
        user.bio = data.bio
    db.commit()
    return user


@router.put("/password", response_model=PublicUser)
def password(data: ChangePassword, db: DB, user: Writer, response: Response):
    db.refresh(user, with_for_update=True)
    verify(user, data.current)
    user.hashed_password = hash_password(data.password)
    db.execute(delete(SessionToken).where(SessionToken.user_id == user.id))
    return issue(db, user, response)


@router.post("/refresh", response_model=PublicUser)
def refresh(request: Request, db: DB, response: Response):
    session = db.scalar(
        select(SessionToken)
        .where(
            SessionToken.digest == digest(request.cookies.get("refresh", "")),
            SessionToken.expires > now(),
        )
        .with_for_update()
    )
    if not session:
        raise HTTPException(401, "Session expired")
    user = db.get(User, session.user_id)
    if user.demo and not DEMO:
        raise HTTPException(401, "Demo unavailable")
    issue(db, user, response, session)
    return public_profile(db, user)


@router.post("/logout", status_code=204)
def logout(request: Request, db: DB, response: Response):
    db.execute(
        delete(SessionToken).where(
            SessionToken.digest == digest(request.cookies.get("refresh", ""))
        )
    )
    db.commit()
    clear_cookies(response)


def clear_cookies(response):
    for key in ("access", "refresh"):
        response.delete_cookie(key, secure=SECURE, httponly=True, samesite="strict")


@router.put("/preferences", response_model=PublicUser)
def preferences(data: Preferences, user: Writer, db: DB):
    for field, value in data.model_dump().items():
        setattr(user, field, value)
    db.commit()
    return user


@router.get("/avatar", response_class=Response)
def photo(user: Viewer):
    if not user.avatar:
        raise HTTPException(404, "No profile photo")
    return Response(content=user.avatar, media_type="image/jpeg")


@router.put("/avatar", response_model=PublicUser)
def upload(
    user: Writer,
    db: DB,
    content_type: str = Header(),
    content: bytes = Body(media_type="image/jpeg"),
):
    user.avatar = avatar_bytes(content, content_type)
    user.avatar_version = secrets.token_hex(8)
    db.commit()
    return user


@router.delete("/avatar", response_model=PublicUser)
def remove_photo(user: Writer, db: DB):
    user.avatar = None
    user.avatar_version = None
    db.commit()
    return user


@router.delete("/me", status_code=204)
def remove(data: DeleteAccount, db: DB, user: Writer, response: Response):
    db.refresh(user, with_for_update=True)
    verify(user, data.current)
    delete_account(db, user)
    clear_cookies(response)
