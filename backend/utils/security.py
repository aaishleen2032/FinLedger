import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from config import DEMO, JWT_SECRET, SECURE
from database import get_db
from models import SessionToken, User

DB = Annotated[Session, Depends(get_db)]
ACCESS_SECONDS = 900
REFRESH_SECONDS = 7 * 86400


def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def now():
    return datetime.now(UTC)


def issue(db, user, response, session=None):
    raw = secrets.token_urlsafe(48)
    if session is None:
        db.execute(delete(SessionToken).where(SessionToken.expires <= now()))
        session = SessionToken(
            user_id=user.id, expires=now() + timedelta(seconds=REFRESH_SECONDS)
        )
        db.add(session)
    session.digest = digest(raw)
    db.flush()
    access = jwt.encode(
        {
            "sub": str(user.id),
            "sid": session.id,
            "exp": now() + timedelta(seconds=ACCESS_SECONDS),
            "iat": now(),
            "iss": "finledger",
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    db.commit()
    for key, value, seconds in [
        ("access", access, ACCESS_SECONDS),
        ("refresh", raw, int((session.expires - now()).total_seconds())),
    ]:
        response.set_cookie(
            key,
            value,
            max_age=seconds,
            secure=SECURE,
            httponly=True,
            samesite="strict",
            path="/",
        )
    return user


def current(request: Request, db: DB):
    try:
        token = jwt.decode(
            request.cookies.get("access", ""),
            JWT_SECRET,
            algorithms=["HS256"],
            issuer="finledger",
            options={"require": ["sub", "sid", "exp", "iat"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Please sign in") from None
    user = db.scalar(
        select(User)
        .join(SessionToken)
        .where(
            SessionToken.id == token["sid"],
            SessionToken.expires > now(),
            User.id == int(token["sub"]),
        )
    )
    if not user or (user.demo and not DEMO):
        raise HTTPException(401, "Please sign in")
    return user


Viewer = Annotated[User, Depends(current)]


def writable(user: Viewer):
    if user.demo:
        raise HTTPException(
            403, "Demo records are read-only. Create an account to save changes."
        )
    return user


Writer = Annotated[User, Depends(writable)]
