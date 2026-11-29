"""Print a strategy graph back to the text language."""

from app.domain.strategy.ir import (
    Action,
    AndExpr,
    CallExpr,
    CompareExpr,
    Expr,
    LiteralExpr,
    OrExpr,
    StrategyIR,
)

_OP = {"gt": ">", "lt": "<", "gte": ">=", "lte": "<=", "eq": "="}
_OR = 1
_AND = 2
_CMP = 3


def format_number(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{value:g}"


def print_expr(expr: Expr, parent: int = 0) -> str:
    if isinstance(expr, CallExpr):
        args = ", ".join(format_number(arg) for arg in expr.args)
        return f"{expr.name}({args})"
    if isinstance(expr, LiteralExpr):
        return format_number(expr.value)
    if isinstance(expr, CompareExpr):
        text = f"{print_expr(expr.left, _CMP)} {_OP[expr.op]} {print_expr(expr.right, _CMP)}"
        return _wrap(text, _CMP, parent)
    if isinstance(expr, AndExpr):
        text = " AND ".join(print_expr(arg, _AND) for arg in expr.args)
        return _wrap(text, _AND, parent)
    if isinstance(expr, OrExpr):
        text = " OR ".join(print_expr(arg, _OR) for arg in expr.args)
        return _wrap(text, _OR, parent)
    raise TypeError(expr)


def print_strategy(strategy: StrategyIR) -> str:
    lines: list[str] = []
    for rule in strategy.rules:
        condition = print_expr(rule.when)
        if rule.else_ is None:
            lines.append(f"IF {condition} THEN {rule.then.value}")
        else:
            lines.append(f"IF ({condition}) {{")
            lines.append(f"    {_action(rule.then)}")
            lines.append("} ELSE {")
            lines.append(f"    {_action(rule.else_)}")
            lines.append("}")
    if strategy.risk.stop_loss_pct is not None:
        lines.append(f"STOPLOSS {format_number(strategy.risk.stop_loss_pct)}%")
    if strategy.risk.take_profit_pct is not None:
        lines.append(f"TAKEPROFIT {format_number(strategy.risk.take_profit_pct)}%")
    return "\n".join(lines)


def _action(action: Action) -> str:
    return action.value


def _wrap(text: str, prec: int, parent: int) -> str:
    if parent > prec:
        return f"({text})"
    return text
