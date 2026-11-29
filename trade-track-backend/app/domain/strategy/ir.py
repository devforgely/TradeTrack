"""Strategy intermediate representation shared by text and a future node canvas."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class Action(StrEnum):
    BUY = "BUY"
    SELL = "SELL"
    SHORT = "SHORT"
    COVER = "COVER"


class CallExpr(BaseModel):
    kind: Literal["call"] = "call"
    name: str
    args: list[float]


class LiteralExpr(BaseModel):
    kind: Literal["literal"] = "literal"
    value: float


class CompareExpr(BaseModel):
    kind: Literal["compare"] = "compare"
    op: Literal["gt", "lt", "gte", "lte", "eq"]
    left: "Expr"
    right: "Expr"


class AndExpr(BaseModel):
    kind: Literal["and"] = "and"
    args: list["Expr"]


class OrExpr(BaseModel):
    kind: Literal["or"] = "or"
    args: list["Expr"]


Expr = Annotated[
    CallExpr | LiteralExpr | CompareExpr | AndExpr | OrExpr,
    Field(discriminator="kind"),
]


class Rule(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    when: Expr
    then: Action
    else_: Action | None = Field(default=None, alias="else")


class Risk(BaseModel):
    stop_loss_pct: float | None = None
    take_profit_pct: float | None = None


class StrategyIR(BaseModel):
    ir_version: Literal[1] = 1
    rules: list[Rule]
    risk: Risk


for _model in (CallExpr, LiteralExpr, CompareExpr, AndExpr, OrExpr, Rule, Risk, StrategyIR):
    _model.model_rebuild()
