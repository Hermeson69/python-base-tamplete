from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.core import AppError, app_error_handler
from src.routes import routes


class RootResponseSchema(BaseModel):
    detail: str = Field(examples=["Welcome to the API"])


app = FastAPI(
    title="Python Base Template API",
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
