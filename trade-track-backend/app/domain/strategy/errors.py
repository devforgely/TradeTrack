"""Errors raised while reading a strategy script."""


class ScriptError(Exception):
    def __init__(self, message: str, line: int, column: int) -> None:
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column


class UnknownSymbolError(Exception):
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        super().__init__(symbol)


class RunConfigError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NoBarsError(Exception):
    def __init__(self, symbol: str, start: str, end: str) -> None:
        self.symbol = symbol
        self.start = start
        self.end = end
        super().__init__(f"No bars for {symbol} between {start} and {end}")
