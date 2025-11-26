# main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI

from fastapi.openapi.utils import get_openapi
from db.connection import init_db_pool, close_db_pool
from api import auth, server, call, recording

@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    await init_db_pool()
    yield
    # shutdown
    await close_db_pool()

xlite = FastAPI(lifespan=lifespan)

def custom_openapi():
    if xlite.openapi_schema:
        return xlite.openapi_schema

    openapi_schema = get_openapi(
        title="Xlite Admin",
        version="1.0.0",
        description="Xlite admin dashboard",
        routes=xlite.routes,
    )

    if "components" not in openapi_schema:
        openapi_schema["components"] = {}

    # ensure securitySchemes exists
    if "securitySchemes" not in openapi_schema["components"]:
        openapi_schema["components"]["securitySchemes"] = {}

    # add  BearerAuth
    openapi_schema["components"]["securitySchemes"]["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT"
    }

    xlite.openapi_schema = openapi_schema
    return xlite.openapi_schema

xlite.openapi = custom_openapi



# add routers
xlite.include_router(auth.router)
xlite.include_router(server.router)
xlite.include_router(call.router)
xlite.include_router(recording.router)