"""Parse request."""

from pydantic import BaseModel


class ParseRequest(BaseModel):
    script: str
