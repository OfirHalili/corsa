import operator
from abc import ABC, abstractmethod
from typing import Any

from app.engine.path_resolver import resolve_value
from app.models.schemas import FlowExecutionError
from app.tasks.registry import get_task_handler

OPERATORS = {
    "==": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
}


class BaseStep(ABC):
    @abstractmethod
    def execute(self, context: dict[str, Any], trace: list[dict]) -> None:
        pass


class TaskStep(BaseStep):
    def __init__(self, step_data: dict[str, Any]):
        self.step_data = step_data
        if "task" not in step_data:
            raise FlowExecutionError("Task step is missing required 'task' field")
        self.task_name = step_data["task"]
        self.step_id = step_data.get("id", self.task_name)
        self.task_input = step_data.get("input", {})

    def execute(self, context: dict[str, Any], trace: list[dict]) -> None:
        resolved_input = {
            key: resolve_value(value, context)
            for key, value in self.task_input.items()
        }

        handler = get_task_handler(self.task_name)
        result = handler.execute(resolved_input)

        context[self.step_id] = result
        trace.append({"id": self.step_id, "type": "task", "ok": True})


class IfStep(BaseStep):
    def __init__(self, step_data: dict[str, Any], step_index: int):
        self.step_data = step_data
        self.step_id = step_data.get("id", f"if_{step_index}")
        if "cond" not in step_data:
            raise FlowExecutionError(f"If step '{self.step_id}' is missing required 'cond' field")
        self.condition = step_data["cond"]
        self.then_steps = step_data.get("then", [])
        self.else_steps = step_data.get("else", [])

    def execute(self, context: dict[str, Any], trace: list[dict]) -> None:
        operator_name = next(iter(self.condition))

        if operator_name not in OPERATORS:
            raise FlowExecutionError(f"Unsupported operator: '{operator_name}'")

        operands = self.condition[operator_name]
        left_value = resolve_value(operands[0], context)
        right_value = resolve_value(operands[1], context)

        if left_value is None or right_value is None:
            raise FlowExecutionError(
                f"Cannot compare None values in condition for step '{self.step_id}'"
            )

        compare_function = OPERATORS[operator_name]
        condition_met = compare_function(left_value, right_value)

        if condition_met:
            branch_name = "then"
            branch_steps = self.then_steps
        else:
            branch_name = "else"
            branch_steps = self.else_steps

        trace.append({"id": self.step_id, "type": "if", "branch": branch_name})

        from app.engine.executor import execute_steps
        execute_steps(branch_steps, context, trace)


class StepFactory:
    @staticmethod
    def create(step_data: dict[str, Any], step_index: int) -> BaseStep:
        step_type = step_data.get("type")

        if step_type == "task":
            return TaskStep(step_data)
        elif step_type == "if":
            return IfStep(step_data, step_index)
        else:
            raise FlowExecutionError(f"Unknown step type: '{step_type}'")
