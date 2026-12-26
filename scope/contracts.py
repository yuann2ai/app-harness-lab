from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Values(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Login(Values):
    model_config = ConfigDict(str_strip_whitespace=False)
    login: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)


class Persona(Values):
    person: str = Field(min_length=1, max_length=64)


class Question(Values):
    question: str = Field(min_length=1, max_length=600)
    ai: bool = True


class Pin(Values):
    pinned: bool


class Revision(Values):
    version: int = Field(ge=1)


class Grade(Values):
    id: int = Field(ge=1, le=5)
    label: str = Field(min_length=1, max_length=16)
    priority: int = Field(ge=1, le=5)


class Mapping(Revision):
    grades: list[Grade] = Field(min_length=5, max_length=5)
    assignments: dict[str, int]


class Apply(Values):
    proposal: str = Field(min_length=32, max_length=32)


class Document(Revision):
    title: str = Field(min_length=1, max_length=95)
    topic: str = Field(min_length=1, max_length=56)
    body: str = Field(min_length=1, max_length=8000)
    keywords: str = Field(default="", max_length=300)
    slot: Literal["A", "B"] | None = None
    amount: int | None = Field(default=None, ge=0, le=9_999_999_999_999)
    metric: str = Field(default="", max_length=35)
    grade_id: int = Field(ge=1, le=5)
    access: Literal["organization", "team", "invited"]
    published: bool


class Grant(Revision):
    recipient: str = Field(min_length=1, max_length=64)
    permission: Literal["owner", "edit", "read"] | None


class Ticket(Values):
    recipient: str = Field(min_length=1, max_length=64)
    note: str = Field(min_length=2, max_length=300)


class Decision(Revision):
    decision: Literal["granted", "declined", "cancelled"]
    doc: str | None = Field(default=None, max_length=64)
