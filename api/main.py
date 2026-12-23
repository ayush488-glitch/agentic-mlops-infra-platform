import hashlib
import os
import secrets
import smtplib
from email.message import EmailMessage

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
container = bool(os.getenv("CONTAINER"))
origin = "http://127.0.0.1:18180"
invited = "pilot@example.test"


from api.db.connection import db


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method != "GET" and request.headers.get("origin", origin) != origin:
        from fastapi.responses import Response

        return Response(status_code=403)
    response = await call_next(request)
    response.headers.update(
        {
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "X-Frame-Options": "DENY",
        }
    )
    return response


def user(request: Request):
    with db() as conn:
        if not conn.execute(
            "SELECT 1 FROM access_keys WHERE key=%s AND session AND expires>now()",
            (digest(request.cookies.get("session", "")),),
        ).fetchone():
            raise HTTPException(401)
    return invited


@app.on_event("startup")
def initialize():
    with db() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS access_keys(key text PRIMARY KEY, session bool, expires timestamptz)"
        )


@app.post("/api/login")
def login(body: dict):
    if body.get("email") != invited:
        raise HTTPException(403)
    token = secrets.token_urlsafe()
    with db() as conn:
        conn.execute("DELETE FROM access_keys WHERE expires<=now()")
        conn.execute(
            "INSERT INTO access_keys VALUES (%s,false,now()+interval '10 minutes')",
            (digest(token),),
        )
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = (
        "workspace@example.test",
        invited,
        "Open your workspace",
    )
    message.set_content(f"{origin}/auth/{token}")
    with smtplib.SMTP(
        "inbox" if container else "127.0.0.1", 1025 if container else 11025, timeout=5
    ) as smtp:
        smtp.send_message(message)
    return {"sent": True}


@app.get("/auth/{token}")
def consume(token: str):
    session = secrets.token_urlsafe()
    with db() as conn:
        if not conn.execute(
            "DELETE FROM access_keys WHERE key=%s AND NOT session AND expires>now() RETURNING 1",
            (digest(token),),
        ).fetchone():
            raise HTTPException(403)
        conn.execute(
            "INSERT INTO access_keys VALUES (%s,true,now()+interval '8 hours')",
            (digest(session),),
        )
    response = RedirectResponse("/")
    response.set_cookie(
        "session", session, httponly=True, samesite="strict", max_age=28800
    )
    return response


@app.get("/api/me")
def me(email=Depends(user)):
    return {"email": email}


from api.connectors.routes import router

app.include_router(router, dependencies=[Depends(user)])

from api.serving.local import router as serving

app.include_router(serving, dependencies=[Depends(user)])

from api.monitoring.signals import measure

app.middleware("http")(measure)
if os.getenv("METRICS_PORT"):
    from prometheus_client import start_http_server

    start_http_server(int(os.environ["METRICS_PORT"]), addr="127.0.0.1")

from api.jobs.routes import router as jobs

app.include_router(jobs, dependencies=[Depends(user)])

app.mount("/", StaticFiles(directory="/web" if container else "web/dist", html=True))
