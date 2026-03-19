from typing import Any

from pydantic import BaseModel


class FlowExecutionError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class FlowDefinition(BaseModel):
    id: str
    steps: list[dict[str, Any]]


class RunRequest(BaseModel):
    flow: FlowDefinition
    context: dict[str, Any]
