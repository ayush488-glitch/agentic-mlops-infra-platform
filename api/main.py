from contextlib import asynccontextmanager
import os
from fastapi import Depends, FastAPI, Request
from fastapi.staticfiles import StaticFiles
from api.auth import initialize, origin, router as auth, user


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
container = bool(os.getenv("CONTAINER"))
app.include_router(auth)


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
