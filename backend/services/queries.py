from fastapi import HTTPException
from sqlalchemy import func, literal, or_, select, union_all

from models import Expense, Income

POSTINGS = {"income": Income, "expense": Expense}


def owned(model, uid):
    return select(model).where(model.user_id == uid)


def find(db, model, uid, key, lock=False):
    query = owned(model, uid).where(model.id == key)
    row = db.scalar(query.with_for_update() if lock else query)
    if not row:
        raise HTTPException(404, "Record not found")
    return row


def postings(uid):
    return union_all(
        *(
            select(
                model.id,
                model.account_id,
                model.date.label("date"),
                model.amount,
                model.category.label("category"),
                model.method,
                model.description.label("description"),
                literal(kind).label("kind"),
            ).where(model.user_id == uid)
            for kind, model in POSTINGS.items()
        )
    ).subquery()


def search(uid, start=None, end=None, q="", category="", sort="newest", kind=None):
    t = postings(uid)
    c = t.c
    query = select(t)
    if start:
        query = query.where(c.date >= start)
    if end:
        query = query.where(c.date <= end)
    if q:
        query = query.where(
            or_(
                c.category.icontains(q, autoescape=True),
                c.description.icontains(q, autoescape=True),
                c.method.icontains(q, autoescape=True),
            )
        )
    if category:
        query = query.where(func.lower(c.category) == category.lower())
    if kind:
        query = query.where(c.kind == kind)
    order = {
        "newest": c.date.desc(),
        "oldest": c.date,
        "highest": c.amount.desc(),
        "lowest": c.amount,
    }[sort]
    return query.order_by(order, c.id.desc(), c.kind)
