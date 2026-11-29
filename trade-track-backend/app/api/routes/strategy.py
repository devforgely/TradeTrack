"""Strategy catalog, presets, and parse."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.domain.strategy.catalog import catalog_payload
from app.domain.strategy.errors import ScriptError
from app.domain.strategy.ir import StrategyIR
from app.domain.strategy.parser import parse_script
from app.domain.strategy.presets import presets_payload

router = APIRouter(tags=["strategy"])


class ParseRequest(BaseModel):
    script: str


def script_error(exc: ScriptError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"errors": [{"line": exc.line, "column": exc.column, "message": exc.message}]},
    )


@router.post("/strategy/parse", response_model=None)
def parse_strategy(body: ParseRequest) -> StrategyIR | JSONResponse:
    try:
        return parse_script(body.script)
    except ScriptError as exc:
        return script_error(exc)


@router.get("/strategy/catalog")
def catalog() -> dict[str, object]:
    return catalog_payload()


@router.get("/strategy/presets")
def presets() -> dict[str, object]:
    return presets_payload()
