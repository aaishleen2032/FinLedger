from io import BytesIO

import bcrypt
from fastapi import HTTPException
from PIL import Image, ImageOps
from sqlalchemy import delete, func, select

from models import (
    Account,
    Budget,
    Expense,
    Goal,
    Income,
    Investment,
    Loan,
    Payment,
    Rule,
    Scenario,
    SessionToken,
    Transfer,
    User,
)

MAX_UPLOAD = 2 * 1024 * 1024
IMAGE_TYPES = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}


def verify(user, current):
    if not current or not bcrypt.checkpw(
        current.encode(), user.hashed_password.encode()
    ):
        raise HTTPException(400, "Incorrect current password")


def available(db, username):
    if db.scalar(select(User.id).where(func.lower(User.username) == username)):
        raise HTTPException(409, "Username is already taken")


def avatar_bytes(content, media_type):
    if len(content) > MAX_UPLOAD:
        raise HTTPException(413, "Choose a photo under 2 MB")
    if media_type not in IMAGE_TYPES:
        raise HTTPException(415, "Use a JPEG, PNG or WebP photo")
    try:
        with Image.open(BytesIO(content), formats=[IMAGE_TYPES[media_type]]) as image:
            if image.width * image.height > 12_000_000 or getattr(
                image, "is_animated", False
            ):
                raise HTTPException(422, "Use a still image up to 12 megapixels")
            square = ImageOps.fit(
                ImageOps.exif_transpose(image).convert("RGB"), (256, 256)
            )
            buffer = BytesIO()
            square.save(buffer, format="JPEG", quality=87)
            return buffer.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise HTTPException(
            422, "Photo is unreadable or does not match its type"
        ) from exc


def delete_account(db, user):
    for model in (
        SessionToken,
        Income,
        Expense,
        Rule,
        Payment,
        Loan,
        Transfer,
        Investment,
        Goal,
        Budget,
        Scenario,
        Account,
    ):
        db.execute(delete(model).where(model.user_id == user.id))
    db.execute(delete(User).where(User.id == user.id))
    db.commit()
