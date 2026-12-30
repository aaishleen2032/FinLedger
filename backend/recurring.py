from datetime import date

from sqlalchemy import select

from database import SessionLocal
from models import User
from services.ledger import run_rules

if __name__ == "__main__":
    with SessionLocal() as db:
        for uid in db.scalars(select(User.id).where(~User.demo)).all():
            run_rules(db, uid, date.today())
            db.commit()
