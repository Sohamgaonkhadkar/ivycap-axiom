"""Validated API inputs."""
from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

from .outreach import INJECTION, RETURN_LANGUAGE
from .research import WEIGHTS


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(Input):
    username: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=180)


class Brief(Input):
    fund_id: str = Field(default="arcadia", max_length=36)
    brief: str = Field(min_length=15, max_length=3000)
    exclusions: list[str] = Field(default_factory=list, max_length=50)
    target: int = Field(default=30, ge=1, le=60)
    scope: Literal["India", "Global", "Both"] | None = None
    categories: list[str] | None = Field(default=None, max_length=15)

    @field_validator("exclusions")
    @classmethod
    def sane_exclusions(cls, entries):
        if any(len(entry) > 180 for entry in entries):
            raise ValueError("An exclusion is too long")
        return [entry.strip() for entry in entries if entry.strip()]


class Fund(Input):
    score_weights: dict[str, int] = Field(default_factory=lambda: WEIGHTS.copy())

    @field_validator("score_weights")
    @classmethod
    def scoring_policy(cls, value):
        if set(value) != set(WEIGHTS) or min(value.values()) < 0 or sum(value.values()) != 100:
            raise ValueError("Provide all six nonnegative scoring weights totalling 100")
        return value


    name: str = Field(min_length=3, max_length=130)
    manager: str = Field(min_length=3, max_length=130)
    location: str = Field(min_length=2, max_length=130)
    type: str = Field(min_length=2, max_length=100)
    objective: str = Field(min_length=5, max_length=260)
    target_crore: float = Field(gt=0, le=1_000_000)
    minimum_crore: float = Field(gt=0, le=1_000_000)
    geography: str = Field(min_length=2, max_length=100)
    stages: str = Field(min_length=2, max_length=100)
    loan_crore: str = Field(min_length=1, max_length=50, pattern=r"^\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?$")
    duration_months: str = Field(min_length=1, max_length=50, pattern=r"^\d+(?:\s*[-–]\s*\d+)?$")
    sectors: str = Field(min_length=2, max_length=170)
    placement: str = Field(min_length=2, max_length=150)
    status: Literal["Active", "Draft", "Archived"]

    @field_validator("name", "manager", "location", "type", "objective", "geography", "stages", "sectors", "placement")
    @classmethod
    def safe_facts(cls, value):
        if RETURN_LANGUAGE.search(value) or INJECTION.search(value):
            raise ValueError("Fund facts cannot contain return claims or instruction overrides")
        return value


class DraftEdit(Input):
    subject: str = Field(min_length=3, max_length=260)
    body: str = Field(min_length=5, max_length=3500)


class Decision(Input):
    note: str = Field(default="", max_length=450)


class Schedule(Input):
    days: int = Field(default=3, ge=0, le=30)


class Block(Input):
    value: str = Field(default="", max_length=180)
    org_id: str | None = Field(default=None, max_length=30)
    reason: str = Field(default="Manual review", max_length=450)


class Reply(Input):
    message: str = Field(min_length=2, max_length=550)


class VoiceRequest(Input):
    run_id: str = Field(min_length=1, max_length=30)
    org_id: str = Field(min_length=1, max_length=30)


class VoiceStart(Input):
    action_id: str = Field(min_length=1, max_length=30)


class VoiceTurn(Input):
    text: str = Field(min_length=1, max_length=650)
    expected_entries: int | None = Field(default=None, ge=1, le=80)


class VoiceAudioConsent(Input):
    allowed: StrictBool


class Relationship(Input):
    stage: str | None = Field(default=None, max_length=50)
    interest: Literal["Unknown", "Hot", "Warm", "Cold"] | None = None
    notes: str | None = Field(default=None, max_length=1400)
    owner: str | None = Field(default=None, max_length=90)
    next_action: str | None = Field(default=None, max_length=240)


class Task(Input):
    employee_id: str = Field(min_length=1, max_length=30)
    title: str = Field(min_length=4, max_length=150)
    due: date
    priority: Literal["Normal", "High", "Urgent"] = "Normal"


class TaskUpdate(Input):
    status: Literal["Open", "In progress", "Done"]
