from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.core import AppError, app_error_handler, env
from src.infra.cache import redis_client
from src.routes import routes
from src.shared import WafCdnMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await redis_client.connect()
    try:
        yield
    finally:
        await redis_client.disconnect()


class RootResponseSchema(BaseModel):
    detail: str = Field(examples=["Welcome to the API"])


app = FastAPI(
    title="Python Base Template API",
    lifespan=lifespan,
    description="Documentação da API utilizando FastAPI e SQLAlchemy Async",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    swagger_ui_parameters={
        "persistAuthorization": True,
        "docExpansion": "list",
        "filter": True,
    },
    openapi_tags=[
        {
            "name": "Root",
            "description": "Endpoint raiz da API",
        },
        {
            "name": "Health",
            "description": "Verificação de saúde e status da aplicação",
        },
        {
            "name": "Auth",
            "description": "Registro, login, renovação de tokens JWT e logout",
        },
        {
            "name": "ForgotPassword",
            "description": "Fluxo de recuperação e redefinição de senha",
        },
    ],
)

origins = [
    "http://localhost",
    "http://localhost:3000",
]

methods = ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"]

blocked_ips = {ip.strip() for ip in env.BLOCKED_IPS.split(",") if ip.strip()}
app.add_middleware(WafCdnMiddleware, blocked_ips=blocked_ips)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=methods,
    allow_headers=["*"],
)

app.add_exception_handler(AppError, app_error_handler)
app.include_router(routes)


@app.get(
    "/",
    operation_id="root",
    response_model=RootResponseSchema,
    response_description="Mensagem de boas-vindas",
    tags=["Root"],
    summary="Boas-vindas da API",
)
async def root() -> RootResponseSchema:
    return RootResponseSchema(detail="Welcome to the API")
