from collections import deque
from functools import lru_cache
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

lock = Lock()


@lru_cache(maxsize=4096)
def buckets(client):
    return deque()


def throttle(request: Request):
    if request.method == "GET":
        return
    if request.url.path.rsplit("/", 1)[-1] not in {
        "signup",
        "login",
        "demo",
        "password",
        "me",
    }:
        return
    now = monotonic()
    with lock:
        bucket = buckets(request.client.host if request.client else "unknown")
        while bucket and bucket[0] <= now - 60:
            bucket.popleft()
        if len(bucket) >= 30:
            raise HTTPException(
                429,
                "Too many attempts. Please wait a minute.",
                headers={"Retry-After": "60"},
            )
        bucket.append(now)
