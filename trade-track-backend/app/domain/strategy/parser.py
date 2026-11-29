"""Parse the strategy language into the shared graph."""

from pathlib import Path

from lark import Lark, Token, Transformer, v_args
from lark.exceptions import UnexpectedInput, VisitError

import app.domain.strategy.indicators  # noqa: F401
from app.domain.strategy.errors import ScriptError
from app.domain.strategy.indicators.registry import REGISTRY as FUNCTIONS
from app.domain.strategy.ir import (
    Action,
    AndExpr,
    CallExpr,
    CompareExpr,
    Expr,
    LiteralExpr,
    OrExpr,
    Risk,
    Rule,
    StrategyIR,
)

_OP = {">": "gt", "<": "lt", ">=": "gte", "<=": "lte", "=": "eq"}


def _nodes(children: list[object]) -> list[object]:
    return [child for child in children if not isinstance(child, Token)]


def _as_expr(value: object) -> Expr:
    if isinstance(value, int | float):
        return LiteralExpr(value=float(value))
    if isinstance(value, CallExpr | LiteralExpr | CompareExpr | AndExpr | OrExpr):
        return value
    raise ScriptError("Expected a value or a comparison", 1, 1)


class _Builder(Transformer):
    def __init__(self) -> None:
        super().__init__()
        self._risk: dict[str, tuple[float, int, int]] = {}

    def start(self, children: list[object]) -> StrategyIR:
        rules: list[Rule] = []
        risk: dict[str, float] = {}
        for child in children:
            if isinstance(child, Rule):
                rules.append(child.model_copy(update={"id": f"r{len(rules) + 1}"}))
                continue
            if isinstance(child, tuple):
                key, value, line, column = child
                label = "STOPLOSS" if key == "stop" else "TAKEPROFIT"
                if key in risk:
                    raise ScriptError(f"{label} is already set", line, column)
                risk[key] = value
        return StrategyIR(
            rules=rules,
            risk=Risk(
                stop_loss_pct=risk.get("stop"),
                take_profit_pct=risk.get("take"),
            ),
        )

    @v_args(meta=True)
    def if_line(self, meta: object, children: list[object]) -> Rule:
        nodes = _nodes(children)
        return Rule(id="", when=_as_expr(nodes[0]), then=self._action(nodes[1], meta))

    @v_args(meta=True)
    def if_block(self, meta: object, children: list[object]) -> Rule:
        nodes = _nodes(children)
        return Rule(id="", when=_as_expr(nodes[0]), then=self._action(nodes[1], meta))

    @v_args(meta=True)
    def if_else(self, meta: object, children: list[object]) -> Rule:
        nodes = _nodes(children)
        return Rule(
            id="",
            when=_as_expr(nodes[0]),
            then=self._action(nodes[1], meta),
            else_=self._action(nodes[2], meta),
        )

    @v_args(meta=True)
    def stop_loss(self, meta: object, children: list[object]) -> tuple[str, float, int, int]:
        return self._percent("stop", children, meta)

    @v_args(meta=True)
    def take_profit(self, meta: object, children: list[object]) -> tuple[str, float, int, int]:
        return self._percent("take", children, meta)

    def expr(self, children: list[object]) -> Expr:
        return _as_expr(children[0])

    def action(self, children: list[object]) -> str:
        return str(children[0])

    def or_expr(self, children: list[object]) -> Expr:
        nodes = [_as_expr(node) for node in _nodes(children)]
        if len(nodes) == 1:
            return nodes[0]
        return OrExpr(args=nodes)

    def and_expr(self, children: list[object]) -> Expr:
        nodes = [_as_expr(node) for node in _nodes(children)]
        if len(nodes) == 1:
            return nodes[0]
        return AndExpr(args=nodes)

    @v_args(meta=True)
    def compare(self, meta: object, children: list[object]) -> Expr:
        op: str | None = None
        nodes: list[object] = []
        for child in children:
            if isinstance(child, Token) and child.type == "COMP":
                op = str(child)
            elif not isinstance(child, Token):
                nodes.append(child)
        if op is None:
            return _as_expr(nodes[0])
        if op not in _OP or len(nodes) != 2:
            raise ScriptError("Expected a comparison", _line(meta), _column(meta))
        return CompareExpr(op=_OP[op], left=_as_expr(nodes[0]), right=_as_expr(nodes[1]))  # type: ignore[arg-type]

    def group(self, children: list[object]) -> Expr:
        return _as_expr(_nodes(children)[0])

    @v_args(meta=True)
    def call(self, meta: object, children: list[object]) -> CallExpr:
        name = ""
        args: list[float] = []
        for child in children:
            if isinstance(child, Token) and child.type == "NAME":
                name = str(child)
            elif isinstance(child, list):
                args = [float(item) for item in child]
        spec = FUNCTIONS.get(name)
        line, column = _line(meta), _column(meta)
        if spec is None:
            raise ScriptError(f"Unknown function {name}", line, column)
        if len(args) != len(spec.params):
            raise ScriptError(
                f"{name} expects {len(spec.params)} argument(s)",
                line,
                column,
            )
        for param, value in zip(spec.params, args, strict=True):
            if param.type == "int" and not float(value).is_integer():
                raise ScriptError(f"{name} {param.name} must be a whole number", line, column)
            if param.min is not None and value < param.min:
                raise ScriptError(
                    f"{name} {param.name} must be at least {param.min:g}", line, column
                )
            if param.max is not None and value > param.max:
                raise ScriptError(
                    f"{name} {param.name} must be at most {param.max:g}", line, column
                )
        return CallExpr(name=name, args=args)

    def arglist(self, children: list[object]) -> list[float]:
        return [float(child) for child in children if not isinstance(child, Token)]

    def NUMBER(self, token: Token) -> float:
        return float(token)

    def _action(self, value: object, meta: object) -> Action:
        name = str(value)
        try:
            return Action(name)
        except ValueError:
            raise ScriptError(f"{name} is not an action", _line(meta), _column(meta)) from None

    def _percent(
        self,
        key: str,
        children: list[object],
        meta: object,
    ) -> tuple[str, float, int, int]:
        value = float(_nodes(children)[0])
        line, column = _line(meta), _column(meta)
        if value <= 0 or value > 100:
            label = "STOPLOSS" if key == "stop" else "TAKEPROFIT"
            raise ScriptError(f"{label} must be between 0 and 100", line, column)
        return key, value, line, column


def _line(meta: object) -> int:
    return int(getattr(meta, "line", 1) or 1)


def _column(meta: object) -> int:
    return int(getattr(meta, "column", 1) or 1)


_GRAMMAR = (Path(__file__).resolve().parent / "grammar.lark").read_text(encoding="utf-8")
_PARSER = Lark(_GRAMMAR, parser="earley", lexer="basic", start="start", propagate_positions=True)


def parse_script(source: str) -> StrategyIR:
    try:
        tree = _PARSER.parse(source.upper())
        built = _Builder().transform(tree)
    except ScriptError:
        raise
    except VisitError as exc:
        if isinstance(exc.orig_exc, ScriptError):
            raise exc.orig_exc from None
        raise
    except UnexpectedInput as exc:
        raise ScriptError("Could not parse this line", exc.line, exc.column) from exc
    if not isinstance(built, StrategyIR):
        raise ScriptError("Could not parse this script", 1, 1)
    return built
