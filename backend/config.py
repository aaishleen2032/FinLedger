import os
from urllib.parse import urlsplit

from dotenv import load_dotenv

load_dotenv()
raw_db_url = os.environ["DATABASE_URL"]
if raw_db_url.startswith("postgres://"):
    raw_db_url = raw_db_url.replace("postgres://", "postgresql+psycopg://", 1)
elif raw_db_url.startswith("postgresql://"):
    raw_db_url = raw_db_url.replace("postgresql://", "postgresql+psycopg://", 1)
DATABASE_URL = raw_db_url
JWT_SECRET = os.environ["JWT_SECRET"]
if len(JWT_SECRET) < 32:
    raise RuntimeError("Set JWT_SECRET to a random secret of at least 32 characters")
SECURE = os.getenv("COOKIE_SECURE", "true").lower() == "true"
DEMO = os.getenv("ENABLE_DEMO", "false").lower() == "true"
PRODUCTION = os.getenv("APP_ENV", "development") == "production"
origins_env = os.getenv("ALLOWED_ORIGINS")
if not origins_env and os.getenv("VERCEL_PROJECT_PRODUCTION_URL"):
    origins_env = f"https://{os.environ['VERCEL_PROJECT_PRODUCTION_URL']}"
if not origins_env:
    raise RuntimeError("Set ALLOWED_ORIGINS")
ORIGINS = [x.strip().rstrip("/") for x in origins_env.split(",") if x.strip()]


def validate_origins(origins, secure, production):
    for origin in origins:
        url = urlsplit(origin)
        if (
            url.scheme not in {"http", "https"}
            or not url.hostname
            or url.username is not None
            or url.path
            or url.query
            or url.fragment
            or "*" in origin
        ):
            raise RuntimeError("Configure explicit browser origins")
        if production and (not secure or url.scheme != "https"):
            raise RuntimeError("Production requires HTTPS origins and Secure cookies")


validate_origins(ORIGINS, SECURE, PRODUCTION)
