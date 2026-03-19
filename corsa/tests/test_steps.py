import pytest

from app.engine.steps import TaskStep, IfStep, StepFactory
from app.models.schemas import FlowExecutionError


class TestTaskStep:
    def test_executes_task_and_stores_result(self):
        # Arrange
        step_data = {"type": "task", "task": "notify", "id": "n1", "input": {"team": "ops"}}
        step = TaskStep(step_data)
        context = {}
        trace = []

        # Act
        step.execute(context, trace)

        # Assert
        assert context["n1"] == {"notified": True, "team": "ops"}
        assert trace == [{"id": "n1", "type": "task", "ok": True}]

    def test_uses_task_name_as_key_when_no_id(self):
        # Arrange
        step_data = {"type": "task", "task": "notify", "input": {"team": "standard"}}
        step = TaskStep(step_data)
        context = {}
        trace = []

        # Act
        step.execute(context, trace)

        # Assert
        assert "notify" in context

    def test_resolves_path_inputs(self):
        # Arrange
        step_data = {
            "type": "task",
            "task": "riskCheck",
            "id": "risk",
            "input": {"amount": "$.transaction.amount", "country": "$.transaction.country"},
        }
        step = TaskStep(step_data)
        context = {"transaction": {"amount": 5000, "country": "US"}}
        trace = []

        # Act
        step.execute(context, trace)

        # Assert
        assert context["risk"] == {"riskScore": 1}


class TestIfStep:
    def test_takes_then_branch_when_condition_true(self):
        # Arrange
        step_data = {
            "type": "if",
            "id": "check",
            "cond": {">=": [10, 5]},
            "then": [{"type": "task", "task": "notify", "input": {"team": "high"}}],
            "else": [{"type": "task", "task": "notify", "input": {"team": "low"}}],
        }
        step = IfStep(step_data, step_index=0)
        context = {}
        trace = []

        # Act
        step.execute(context, trace)

        # Assert
        assert trace[0] == {"id": "check", "type": "if", "branch": "then"}
        assert context["notify"]["team"] == "high"

    def test_takes_else_branch_when_condition_false(self):
        # Arrange
        step_data = {
            "type": "if",
            "id": "check",
            "cond": {">=": [3, 8]},
            "then": [{"type": "task", "task": "notify", "input": {"team": "high"}}],
            "else": [{"type": "task", "task": "notify", "input": {"team": "low"}}],
        }
        step = IfStep(step_data, step_index=0)
        context = {}
        trace = []

        # Act
        step.execute(context, trace)

        # Assert
        assert trace[0] == {"id": "check", "type": "if", "branch": "else"}
        assert context["notify"]["team"] == "low"

    def test_raises_on_unsupported_operator(self):
        # Arrange
        step_data = {
            "type": "if",
            "id": "bad",
            "cond": {"**": [1, 2]},
            "then": [],
            "else": [],
        }
        step = IfStep(step_data, step_index=0)

        # Act & Assert
        with pytest.raises(FlowExecutionError, match="Unsupported operator"):
            step.execute({}, [])

    def test_falls_back_to_index_id_when_no_id(self):
        # Arrange
        step_data = {
            "type": "if",
            "cond": {"==": [1, 1]},
            "then": [],
            "else": [],
        }
        step = IfStep(step_data, step_index=3)
        trace = []

        # Act
        step.execute({}, trace)

        # Assert
        assert trace[0]["id"] == "if_3"


class TestStepFactory:
    def test_creates_task_step(self):
        # Arrange
        step_data = {"type": "task", "task": "notify", "input": {}}

        # Act
        step = StepFactory.create(step_data, step_index=0)

        # Assert
        assert isinstance(step, TaskStep)

    def test_creates_if_step(self):
        # Arrange
        step_data = {"type": "if", "cond": {"==": [1, 1]}, "then": [], "else": []}

        # Act
        step = StepFactory.create(step_data, step_index=0)

        # Assert
        assert isinstance(step, IfStep)

    def test_raises_on_unknown_type(self):
        # Arrange
        step_data = {"type": "loop"}

        # Act & Assert
        with pytest.raises(FlowExecutionError, match="Unknown step type"):
            StepFactory.create(step_data, step_index=0)
