"""
JobPilot AI — Pydantic Schemas: Auth & Users
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, model_validator


# ── Registration ──────────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)

    @model_validator(mode="after")
    def validate_password(self) -> "UserRegister":
        from app.core.security import validate_password_strength

        errors = validate_password_strength(self.password)
        if errors:
            raise ValueError("; ".join(errors))
        return self


class UserLogin(BaseModel):
    email: EmailStr
    password: str


# ── Tokens ────────────────────────────────────────────────────────────────────
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class TokenRefresh(BaseModel):
    refresh_token: str


class TokenPayload(BaseModel):
    sub: str
    exp: datetime
    type: str


# ── User Responses ────────────────────────────────────────────────────────────
class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str]
    is_active: bool
    is_verified: bool
    is_admin: bool
    created_at: datetime
    last_login_at: Optional[datetime]

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, max_length=255)


class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_new_password(self) -> "ChangePassword":
        from app.core.security import validate_password_strength

        errors = validate_password_strength(self.new_password)
        if errors:
            raise ValueError("; ".join(errors))
        return self
