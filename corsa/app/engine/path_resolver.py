from typing import Any

from app.models.schemas import FlowExecutionError


def resolve_value(value: Any, context: dict[str, Any]) -> Any:
    if not isinstance(value, str) or not value.startswith("$."):
        return value

    path_parts = value[2:].split(".")
    current = context

    for part in path_parts:
        if not isinstance(current, dict) or part not in current:
            raise FlowExecutionError(f"Cannot resolve path '{value}' in context")
        current = current[part]

    return current
