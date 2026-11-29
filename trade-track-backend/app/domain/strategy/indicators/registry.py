"""Indicator catalog. New functions register here and do not change the grammar."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import pandas as pd

ParamType = Literal["int", "float"]
Compute = Callable[[pd.DataFrame, list[float]], pd.Series]


@dataclass(frozen=True)
class ParamSpec:
    name: str
    type: ParamType
    default: float
    min: float | None = None
    max: float | None = None


@dataclass(frozen=True)
class IndicatorSpec:
    name: str
    group: str
    signature: str
    description: str
    detail: str
    params: tuple[ParamSpec, ...]
    compute: Compute


REGISTRY: dict[str, IndicatorSpec] = {}


def register(spec: IndicatorSpec) -> IndicatorSpec:
    REGISTRY[spec.name] = spec
    return spec


def series(values: object, index: pd.Index) -> pd.Series:
    return pd.Series(values, index=index, dtype=float)
