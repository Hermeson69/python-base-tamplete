import re
from datetime import datetime
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


def validate_password_strength(v: str) -> str:
    if not re.search(r"[A-Z]", v):
        raise ValueError("A senha deve ter ao menos uma letra maiúscula.")
    if not re.search(r"[0-9]", v):
        raise ValueError("A senha deve ter ao menos um número.")
    return v


class RegisterClientSchema(BaseModel):
    name: str = Field(
        min_length=1,
        description="Nome completo do usuário",
        examples=["Hermeson Alves"],
    )
    email: EmailStr = Field(
        description="Email válido para cadastro e login",
        examples=["hermeson@example.com"],
    )
    password: str = Field(
        min_length=6,
        description="Senha com no mínimo 6 caracteres, 1 letra maiúscula e 1 número",
        examples=["Senha123"],
    )
    phone: Optional[str] = Field(
        default=None,
        min_length=1,
        description="Telefone de contato (opcional)",
        examples=["+5585999999999"],
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return validate_password_strength(v)


class LoginClientSchema(BaseModel):
    email: EmailStr = Field(
        description="Email cadastrado",
        examples=["hermeson@example.com"],
    )
    password: str = Field(
        min_length=6,
        description="Senha do usuário",
        examples=["Senha123"],
    )


class SendPasswordResetSchema(BaseModel):
    email: EmailStr = Field(
        min_length=6,
        description="Email da conta que receberá o código de recuperação",
        examples=["hermeson@example.com"],
    )


class CheckPasswordResetSchema(BaseModel):
    user_token_id: str = Field(
        min_length=1,
        description="Identificador retornado em /forgotpassword/send",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    code: str = Field(
        min_length=1,
        description="Código numérico de 6 dígitos",
        examples=["482910"],
    )


class ResetPasswordSchema(BaseModel):
    reset_token: str = Field(
        min_length=1,
        description="Token temporário retornado em /forgotpassword/check",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
    )
    new_password: str = Field(
        min_length=6,
        description="Nova senha (mínimo 6 caracteres, 1 maiúscula e 1 número)",
        examples=["NovaSenha123"],
    )
    confirm_new_password: str = Field(
        min_length=6,
        description="Confirmação da nova senha",
        examples=["NovaSenha123"],
    )

    @field_validator("new_password", "confirm_new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return validate_password_strength(v)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_new_password:
            raise ValueError("As senhas não conferem.")
        return self


class RefreshTokenSchema(BaseModel):
    refresh_token: str = Field(
        min_length=1,
        description="Refresh token JWT obtido no login",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
    )


class LogoutSchema(BaseModel):
    refresh_token: str = Field(
        min_length=1,
        description="Refresh token JWT da sessão atual",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
    )
    logout_all_devices: bool = Field(
        default=False,
        description="Se true, encerra a sessão em todos os dispositivos",
        examples=[False],
    )


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProfileResponseSchema(ORMModel):
    full_name: str = Field(examples=["Hermeson Alves"])
    phone: Optional[str] = Field(examples=["+5585999999999"])
    avatar_image: Optional[str] = Field(examples=[None])
    created_at: datetime = Field(examples=["2026-12-01T12:00:00Z"])


class RegisterResponseSchema(ORMModel):
    public_id: str = Field(examples=["550e8400-e29b-41d4-a716-446655440000"])
    email: EmailStr = Field(examples=["hermeson@example.com"])
    created_at: datetime = Field(examples=["2026-12-01T12:00:00Z"])
    updated_at: datetime = Field(examples=["2026-12-01T12:00:00Z"])
    profile: ProfileResponseSchema


class LoginUserSchema(ORMModel):
    public_id: str = Field(examples=["550e8400-e29b-41d4-a716-446655440000"])
    email: EmailStr = Field(examples=["hermeson@example.com"])
    profile: ProfileResponseSchema


class LoginResponseSchema(ORMModel):
    access_token: str = Field(examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])
    refresh_token: str = Field(examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])
    user: LoginUserSchema


class RefreshTokenResponseSchema(ORMModel):
    access_token: str = Field(examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])
    refresh_token: str = Field(examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])


class LogoutResponseSchema(ORMModel):
    success: bool = Field(examples=[True])


class SendPasswordResetResponseSchema(ORMModel):
    email: EmailStr = Field(examples=["hermeson@example.com"])
    user_token_id: Optional[str] = Field(
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    expires_at: datetime = Field(examples=["2026-12-01T12:10:00Z"])


class CheckPasswordResetResponseSchema(ORMModel):
    reset_token: str = Field(examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])


class ResetPasswordUserSchema(ORMModel):
    public_id: str = Field(examples=["550e8400-e29b-41d4-a716-446655440000"])
    email: EmailStr = Field(examples=["hermeson@example.com"])
    profile: ProfileResponseSchema


class ResetPasswordResponseSchema(ORMModel):
    access_token: str = Field(examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])
    refresh_token: str = Field(examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])
    user: ResetPasswordUserSchema
