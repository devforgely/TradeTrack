"""HTTP error bodies shared by more than one route."""

from fastapi.responses import JSONResponse

from app.domain.strategy.errors import ScriptError


def script_error(exc: ScriptError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"errors": [{"line": exc.line, "column": exc.column, "message": exc.message}]},
    )
