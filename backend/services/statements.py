import csv
import hashlib
import io

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select

from models import Account
from schemas.ledger import ImportResult, Transaction
from services.queries import POSTINGS, find, search

FIELDS = ["date", "kind", "category", "amount", "method", "description"]


def fingerprint(kind, entry):
    return hashlib.sha256(
        f"{kind}|{entry.account_id}|{entry.date}|{entry.amount:.2f}|{entry.category.casefold()}|{(entry.description or '').strip().casefold()}".encode()
    ).hexdigest()


def process(db, user, data, commit):
    find(db, Account, user.id, data.account_id, lock=commit)
    reader = csv.DictReader(io.StringIO(data.content.lstrip("\ufeff")), strict=True)
    try:
        columns = reader.fieldnames or []
        if (
            len(columns) != len(set(columns))
            or not 1 <= len(columns) <= 40
            or any(not x.strip() or len(x) > 80 for x in columns)
        ):
            raise HTTPException(422, "Use 1–40 distinct nonempty CSV headings")
        mapping = {field: data.mapping.get(field, field) for field in FIELDS}
        seen = {
            fingerprint(row.kind, row)
            for row in db.execute(search(user.id))
            if row.account_id == data.account_id
        }
        for model in POSTINGS.values():
            seen.update(
                db.scalars(
                    select(model.fingerprint).where(
                        model.user_id == user.id, model.fingerprint.is_not(None)
                    )
                )
            )
        result = ImportResult(columns=columns, preview=[], errors=[], count=0)
        pending = []
        for n, row in enumerate(reader, 2):
            if n > 2001:
                raise HTTPException(413, "Limit each import to 2,000 rows")
            values = {
                key: (row.get(header) or "").strip() for key, header in mapping.items()
            }
            if len(result.preview) < 5:
                result.preview.append(values.copy())
            kind = values.pop("kind").lower()
            values["method"] = values["method"] or "Other"
            try:
                if kind not in POSTINGS or None in row:
                    raise ValueError("Check column count and use income or expense")
                if len(values["date"]) != 10:
                    raise ValueError("Use YYYY-MM-DD")
                entry = Transaction(account_id=data.account_id, **values)
                code = fingerprint(kind, entry)
                if code in seen:
                    raise ValueError("Duplicate transaction")
                seen.add(code)
                pending.append(
                    POSTINGS[kind](
                        user_id=user.id, fingerprint=code, **entry.model_dump()
                    )
                )
            except ValidationError as exc:
                error = exc.errors()[0]
                result.errors.append(
                    {"row": n, "reason": str(error["loc"][0]) + " " + error["msg"]}
                )
            except ValueError as exc:
                result.errors.append({"row": n, "reason": str(exc)})
    except csv.Error:
        raise HTTPException(422, "Malformed CSV or oversized field") from None
    result.count = len(pending)
    if not result.count and not result.errors:
        raise HTTPException(422, "Statement is empty")
    if commit and not result.errors:
        db.add_all(pending)
        db.commit()
        result.committed = True
    return result


def export(db, uid):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([*FIELDS, "account_id"])

    def safe(value):
        return (
            "'" + value
            if isinstance(value, str)
            and value.lstrip().startswith(("=", "+", "-", "@"))
            else value
        )

    for row in db.execute(search(uid)):
        writer.writerow([safe(getattr(row, k)) for k in [*FIELDS, "account_id"]])
    return out.getvalue()
