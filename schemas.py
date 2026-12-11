
from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


# ==========================
# VALIDAÇÕES DOS TUTORES
# ==========================

class TutorCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    telefone: str = Field(min_length=1, max_length=20)
    email: EmailStr | None = None


class TutorUpdate(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    telefone: str = Field(min_length=1, max_length=20)
    email: EmailStr | None = None


# VALIDAÇÕES DOS PETS

class PetCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=60)

    especie: Literal[
        "cachorro",
        "gato",
        "ave",
        "roedor",
        "outro"
    ]

    raca: str | None = None

    data_nascimento: date

    peso_kg: float = Field(gt=0, le=200)

    tutor_id: int = Field(gt=0)

    @field_validator("data_nascimento")
    @classmethod
    def validar_data_nascimento(cls, valor):
        if valor > date.today():
            raise ValueError("A data de nascimento não pode ser futura.")
        return valor


class PetUpdate(BaseModel):
    nome: str = Field(min_length=2, max_length=60)

    especie: Literal[
        "cachorro",
        "gato",
        "ave",
        "roedor",
        "outro"
    ]

    raca: str | None = None

    data_nascimento: date

    peso_kg: float = Field(gt=0, le=200)

    tutor_id: int = Field(gt=0)

    @field_validator("data_nascimento")
    @classmethod
    def validar_data_nascimento(cls, valor):
        if valor > date.today():
            raise ValueError("A data de nascimento não pode ser futura.")
        return valor

class LoginRequest(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1)
