from typing import Any

from app.engine.steps import StepFactory


def execute_steps(
    steps: list[dict[str, Any]], context: dict[str, Any], trace: list[dict]
) -> None:
    for step_index, step_data in enumerate(steps):
        step = StepFactory.create(step_data, step_index)
        step.execute(context, trace)


def run_flow(flow: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    trace: list[dict] = []
    execute_steps(flow["steps"], context, trace)
    return {"context": context, "trace": trace}
