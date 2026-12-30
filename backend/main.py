import json
import logging
import os
from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

import models
from config import DEMO, ORIGINS, PRODUCTION
from database import Base, SessionLocal, engine
from routers import auth, calculators, dashboard, ledger
from seed import seed


def csrf_header(x_finledger: str = Header(default="1")):
    return x_finledger


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.getenv("AUTO_INIT_DB", "").lower() == "true" or os.getenv("VERCEL"):
        _ = models
        try:
            Base.metadata.create_all(bind=engine)
            if DEMO:
                with SessionLocal() as db:
                    seed(db, date.today())
        except IntegrityError:
            pass
    yield


app = FastAPI(
    lifespan=lifespan,
    dependencies=[Depends(csrf_header)],
    title="FinLedger",
    openapi_url=None if PRODUCTION else "/openapi.json",
    version="1.0",
    description="Use X-FinLedger: 1 on writes and the configured browser origin. Sign in to set HttpOnly cookies.",
)
logger = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method not in {"GET", "OPTIONS", "HEAD"} and (
        request.headers.get("x-finledger") != "1"
        or request.headers.get("origin") not in ORIGINS
    ):
        return JSONResponse({"detail": "Untrusted origin or missing CSRF header"}, 403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    route = request.scope.get("route")
    logger.info(
        json.dumps(
            {
                "method": request.method,
                "route": getattr(route, "path", "unknown"),
                "status": response.status_code,
            }
        )
    )
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "X-FinLedger"],
)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    error = exc.errors()[0]
    field = " ".join(str(x) for x in error["loc"][1:] if isinstance(x, (int, str)))
    return JSONResponse({"detail": f"{field} {error['msg']}".strip()}, 422)


@app.exception_handler(SQLAlchemyError)
async def storage_error(request, exc):
    if isinstance(exc, IntegrityError):
        return JSONResponse(
            {
                "detail": "Duplicate or linked record. Check existing entries and dependencies."
            },
            409,
        )
    return JSONResponse({"detail": "Database unavailable"}, 503)


for module in [dashboard, ledger, auth, calculators]:
    app.include_router(module.router)


@app.get("/")
def home():
    return {"message": "FinLedger API"}


@app.get("/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT id FROM accounts LIMIT 1"))
    return {"status": "ok"}
