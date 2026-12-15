"""One private owner, no public enrollment or external identity service."""

import hashlib
import os
from pathlib import Path
import secrets
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from api.db.connection import db, container

router = APIRouter()
origin = os.getenv("WORKSPACE_ORIGIN", "http://127.0.0.1:18180")
url = urlsplit(origin)
secure = url.scheme == "https"
if origin != "http://127.0.0.1:18180" and (
    not secure or not url.hostname or origin != "https://" + url.hostname
):
    raise RuntimeError("Expected a canonical HTTPS origin")
cookie = "__Host-workspace" if secure else "workspace"
verifier = Path("/dev/shm/owner" if container else ".local/workspace-verifier")


def digest(session):
    # Rotation invalidates all prior sessions, including after restarting the VM.
    return hashlib.sha256(verifier.read_bytes() + session.encode()).hexdigest()


def initialize():
    if len(verifier.read_bytes()) != 80:
        raise RuntimeError("Invalid owner verifier")
    with db() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS owner_sessions (
            token_hash text PRIMARY KEY, expires timestamptz NOT NULL);
        CREATE TABLE IF NOT EXISTS owner_attempts (attempted timestamptz NOT NULL DEFAULT now());
        """)


def user(request: Request):
    token = request.cookies.get(cookie)
    if not token:
        raise HTTPException(401)
    with db() as conn:
        if not conn.execute(
            "SELECT 1 FROM owner_sessions WHERE token_hash=%s AND expires>now()",
            (digest(token),),
        ).fetchone():
            raise HTTPException(401)
    return "owner"


@router.post("/api/login")
def login(body: dict, response: Response):
    password = body.get("password")
    if not isinstance(password, str) or not 1 <= len(password) <= 256:
        raise HTTPException(401)
    with db() as conn:
        # Serialize attempts for the single owner, including across workers.
        conn.execute("SELECT pg_advisory_xact_lock(483045)")
        conn.execute(
            "DELETE FROM owner_attempts WHERE attempted < now()-interval '1 minute'"
        )
        if conn.execute("SELECT count(*) FROM owner_attempts").fetchone()[0] >= 6:
            raise HTTPException(
                429, "Try again in one minute.", headers={"Retry-After": "60"}
            )
        record = verifier.read_bytes()
        supplied = hashlib.scrypt(
            password.encode(), salt=record[:16], n=2**15, r=8, p=3, maxmem=64 * 1024**2
        )
        valid = secrets.compare_digest(supplied, record[16:])
        if not valid:
            conn.execute("INSERT INTO owner_attempts DEFAULT VALUES")
        else:
            conn.execute("DELETE FROM owner_attempts")
            conn.execute("DELETE FROM owner_sessions WHERE expires<=now()")
            token = secrets.token_urlsafe()
            conn.execute(
                "INSERT INTO owner_sessions VALUES (%s,now()+interval '8 hours')",
                (digest(token),),
            )
    if not valid:
        raise HTTPException(401)
    response.set_cookie(
        cookie, token, httponly=True, secure=secure, samesite="strict", max_age=28800
    )
    return {"user": "owner"}


@router.post("/api/logout")
def logout(request: Request, response: Response):
    with db() as conn:
        conn.execute(
            "DELETE FROM owner_sessions WHERE token_hash=%s",
            (digest(request.cookies.get(cookie, "")),),
        )
    response.delete_cookie(cookie, secure=secure, httponly=True, samesite="strict")
    return {"signed_out": True}


@router.get("/api/me")
def me(account=Depends(user)):
    return {"user": account}
