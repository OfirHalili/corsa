# Corsa Flow Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a FastAPI service with `POST /run` that executes a flow (list of steps) against a context and returns the updated context + execution trace.

**Architecture:** Strategy/Command pattern — each step type (task, if) is a class with an `execute` method. A FlowExecutor orchestrates execution by iterating steps and delegating to the correct class. Task handlers are registered in a dictionary registry.

**Tech Stack:** Python, FastAPI, Pydantic, pytest

**Spec:** `docs/superpowers/specs/2026-03-19-corsa-flow-engine-design.md`

---

## File Structure

| File | Responsibility |
|------|---------------|
| `main.py` | FastAPI app creation, exception handler, include router |
| `app/__init__.py` | Empty |
| `app/models/__init__.py` | Empty |
| `app/models/schemas.py` | Pydantic request model, FlowExecutionError |
| `app/engine/__init__.py` | Empty |
| `app/engine/path_resolver.py` | Resolve `$.x.y` paths from context dict |
| `app/engine/steps.py` | BaseStep, TaskStep, IfStep, StepFactory |
| `app/engine/executor.py` | FlowExecutor — iterate steps, collect trace |
| `app/tasks/__init__.py` | Empty |
| `app/tasks/registry.py` | TaskRegistry — map task names to handler classes |
| `app/tasks/risk_check.py` | RiskCheckTask handler |
| `app/tasks/notify.py` | NotifyTask handler |
| `app/api/__init__.py` | Empty |
| `app/api/routes.py` | POST /run endpoint |
| `tests/__init__.py` | Empty |
| `tests/test_flow_happy_path.py` | Happy path integration tests |
| `tests/test_flow_invalid.py` | Invalid input tests |
| `requirements.txt` | Dependencies |

---

## Task 1: Project scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `main.py`
- Create: all `__init__.py` files
- Create: `app/models/schemas.py`

- [ ] **Step 1: Create requirements.txt**

```
fastapi==0.115.0
uvicorn==0.30.0
pydantic==2.9.0
pytest==8.3.0
httpx==0.27.0
```

- [ ] **Step 2: Create all __init__.py files and directory structure**

Create empty `__init__.py` in: `app/`, `app/models/`, `app/engine/`, `app/tasks/`, `app/api/`, `tests/`

- [ ] **Step 3: Create Pydantic schemas and FlowExecutionError**

File: `app/models/schemas.py`

```python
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
```

- [ ] **Step 4: Create minimal main.py**

File: `main.py`

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.models.schemas import FlowExecutionError

app = FastAPI()


@app.exception_handler(FlowExecutionError)
async def flow_execution_error_handler(request: Request, error: FlowExecutionError):
    return JSONResponse(status_code=400, content={"error": error.message})
```

- [ ] **Step 5: Install dependencies and verify imports**

Run: `pip install -r requirements.txt`
Run: `python -c "from app.models.schemas import RunRequest, FlowExecutionError; print('OK')"`
Expected: `OK`

- [ ] **Step 6: Commit**

```bash
git add requirements.txt main.py app/ tests/
git commit -m "Scaffold project structure with Pydantic schemas"
```

---

## Task 2: PathResolver

**Files:**
- Create: `app/engine/path_resolver.py`
- Create: `tests/test_path_resolver.py`

- [ ] **Step 1: Write failing tests**

File: `tests/test_path_resolver.py`

```python
import pytest

from app.engine.path_resolver import resolve_value
from app.models.schemas import FlowExecutionError


class TestResolveValue:
    def test_resolves_nested_path(self):
        # Arrange
        context = {"transaction": {"amount": 12500}}

        # Act
        result = resolve_value("$.transaction.amount", context)

        # Assert
        assert result == 12500

    def test_returns_literal_string(self):
        # Arrange
        context = {}

        # Act
        result = resolve_value("hello", context)

        # Assert
        assert result == "hello"

    def test_returns_literal_number(self):
        # Arrange
        context = {}

        # Act
        result = resolve_value(42, context)

        # Assert
        assert result == 42

    def test_raises_on_unresolvable_path(self):
        # Arrange
        context = {"transaction": {"amount": 100}}

        # Act & Assert
        with pytest.raises(FlowExecutionError, match="Cannot resolve path"):
            resolve_value("$.missing.field", context)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_path_resolver.py -v`
Expected: FAIL — `ImportError`

- [ ] **Step 3: Implement PathResolver**

File: `app/engine/path_resolver.py`

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_path_resolver.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add app/engine/path_resolver.py tests/test_path_resolver.py
git commit -m "Add PathResolver for $.x.y context path resolution"
```

---

## Task 3: Task handlers (RiskCheck + Notify)

**Files:**
- Create: `app/tasks/risk_check.py`
- Create: `app/tasks/notify.py`
- Create: `app/tasks/registry.py`
- Create: `tests/test_tasks.py`

- [ ] **Step 1: Write failing tests**

File: `tests/test_tasks.py`

```python
import pytest

from app.tasks.risk_check import RiskCheckTask
from app.tasks.notify import NotifyTask


class TestRiskCheckTask:
    @pytest.mark.parametrize(
        "amount, country, expected_score",
        [
            (12500, "IL", 3),
            (5000, "US", 1),
            (0, "US", 0),
            (150000, "IL", 10),
        ],
        ids=["IL-medium", "US-low", "zero-amount", "clamped-high"],
    )
    def test_calculates_risk_score(self, amount, country, expected_score):
        # Arrange
        task = RiskCheckTask()
        task_input = {"amount": amount, "country": country}

        # Act
        result = task.execute(task_input)

        # Assert
        assert result == {"riskScore": expected_score}


class TestNotifyTask:
    def test_notifies_with_provided_team(self):
        # Arrange
        task = NotifyTask()
        task_input = {"team": "high_risk"}

        # Act
        result = task.execute(task_input)

        # Assert
        assert result == {"notified": True, "team": "high_risk"}

    def test_defaults_to_standard_team(self):
        # Arrange
        task = NotifyTask()
        task_input = {}

        # Act
        result = task.execute(task_input)

        # Assert
        assert result == {"notified": True, "team": "standard"}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_tasks.py -v`
Expected: FAIL — `ImportError`

- [ ] **Step 3: Implement RiskCheckTask**

File: `app/tasks/risk_check.py`

```python
import math
from typing import Any


class RiskCheckTask:
    def execute(self, task_input: dict[str, Any]) -> dict[str, Any]:
        amount = task_input["amount"]
        country = task_input["country"]
        country_bonus = 1 if country == "IL" else 0
        raw_score = math.ceil(amount / 10000 + country_bonus)
        clamped_score = max(0, min(10, raw_score))
        return {"riskScore": clamped_score}
```

- [ ] **Step 4: Implement NotifyTask**

File: `app/tasks/notify.py`

```python
from typing import Any


class NotifyTask:
    def execute(self, task_input: dict[str, Any]) -> dict[str, Any]:
        team = task_input.get("team", "standard")
        return {"notified": True, "team": team}
```

- [ ] **Step 5: Implement TaskRegistry**

File: `app/tasks/registry.py`

```python
from app.models.schemas import FlowExecutionError
from app.tasks.risk_check import RiskCheckTask
from app.tasks.notify import NotifyTask

TASK_REGISTRY = {
    "riskCheck": RiskCheckTask,
    "notify": NotifyTask,
}


def get_task_handler(task_name: str):
    if task_name not in TASK_REGISTRY:
        raise FlowExecutionError(f"Unknown task: '{task_name}'")
    return TASK_REGISTRY[task_name]()
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `pytest tests/test_tasks.py -v`
Expected: 6 passed

- [ ] **Step 7: Commit**

```bash
git add app/tasks/ tests/test_tasks.py
git commit -m "Add RiskCheck and Notify task handlers with registry"
```

---

## Task 4: Step classes (TaskStep, IfStep, StepFactory)

**Files:**
- Create: `app/engine/steps.py`
- Create: `tests/test_steps.py`

- [ ] **Step 1: Write failing tests**

File: `tests/test_steps.py`

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_steps.py -v`
Expected: FAIL — `ImportError`

- [ ] **Step 3: Implement step classes**

File: `app/engine/steps.py`

```python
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
```

- [ ] **Step 4: Create executor (needed by IfStep)**

File: `app/engine/executor.py`

```python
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
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/test_steps.py -v`
Expected: 9 passed

- [ ] **Step 6: Commit**

```bash
git add app/engine/steps.py app/engine/executor.py tests/test_steps.py
git commit -m "Add TaskStep, IfStep, StepFactory, and FlowExecutor"
```

---

## Task 5: API endpoint

**Files:**
- Create: `app/api/routes.py`
- Modify: `main.py` — add router include

- [ ] **Step 1: Implement routes**

File: `app/api/routes.py`

```python
from fastapi import APIRouter

from app.engine.executor import run_flow
from app.models.schemas import RunRequest

router = APIRouter()


@router.post("/run")
async def run_endpoint(request: RunRequest):
    result = run_flow(request.flow.model_dump(), request.context)
    return result
```

- [ ] **Step 2: Wire router into main.py**

File: `main.py` — add at the end:

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.models.schemas import FlowExecutionError

app = FastAPI()


@app.exception_handler(FlowExecutionError)
async def flow_execution_error_handler(request: Request, error: FlowExecutionError):
    return JSONResponse(status_code=400, content={"error": error.message})


app.include_router(router)
```

- [ ] **Step 3: Verify server starts**

Run: `python -c "from main import app; print('OK')"`
Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add app/api/routes.py main.py
git commit -m "Add POST /run endpoint and wire up FastAPI router"
```

---

## Task 6: Integration tests

**Files:**
- Create: `tests/test_flow_happy_path.py`
- Create: `tests/test_flow_invalid.py`

- [ ] **Step 1: Write happy path tests**

File: `tests/test_flow_happy_path.py`

```python
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


class TestTransactionReviewFlow:
    def test_full_transaction_review(self):
        # Arrange
        request_body = {
            "flow": {
                "id": "transaction_review_v1",
                "steps": [
                    {
                        "type": "task",
                        "task": "riskCheck",
                        "id": "risk",
                        "input": {
                            "amount": "$.transaction.amount",
                            "country": "$.transaction.country",
                        },
                    },
                    {
                        "type": "if",
                        "id": "route",
                        "cond": {">=": ["$.risk.riskScore", 8]},
                        "then": [
                            {
                                "type": "task",
                                "task": "notify",
                                "input": {"team": "high_risk"},
                            }
                        ],
                        "else": [
                            {
                                "type": "task",
                                "task": "notify",
                                "input": {"team": "standard"},
                            }
                        ],
                    },
                ],
            },
            "context": {"transaction": {"amount": 12500, "country": "IL"}},
        }

        # Act
        response = client.post("/run", json=request_body)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["context"]["risk"] == {"riskScore": 3}
        assert data["context"]["notify"] == {"notified": True, "team": "standard"}
        assert data["trace"] == [
            {"id": "risk", "type": "task", "ok": True},
            {"id": "route", "type": "if", "branch": "else"},
            {"id": "notify", "type": "task", "ok": True},
        ]


class TestSimpleNotifyFlow:
    def test_single_notify_task(self):
        # Arrange
        request_body = {
            "flow": {
                "id": "simple_notify",
                "steps": [
                    {
                        "type": "task",
                        "task": "notify",
                        "input": {"team": "ops"},
                    }
                ],
            },
            "context": {},
        }

        # Act
        response = client.post("/run", json=request_body)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["context"]["notify"] == {"notified": True, "team": "ops"}
        assert data["trace"] == [{"id": "notify", "type": "task", "ok": True}]
```

- [ ] **Step 2: Write invalid case tests**

File: `tests/test_flow_invalid.py`

```python
import pytest

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


class TestInvalidFlows:
    @pytest.mark.parametrize(
        "steps, expected_error",
        [
            (
                [{"type": "if", "id": "bad", "cond": {"**": [1, 2]}, "then": [], "else": []}],
                "Unsupported operator",
            ),
            (
                [{"type": "task", "task": "unknownTask", "input": {}}],
                "Unknown task",
            ),
            (
                [{"type": "task", "task": "riskCheck", "input": {"amount": "$.missing.field", "country": "US"}}],
                "Cannot resolve path",
            ),
            (
                [{"type": "task", "input": {}}],
                "missing required 'task' field",
            ),
        ],
        ids=["unsupported-operator", "unknown-task", "unresolvable-path", "malformed-task-step"],
    )
    def test_returns_400_for_invalid_flow(self, steps, expected_error):
        # Arrange
        request_body = {
            "flow": {"id": "test", "steps": steps},
            "context": {},
        }

        # Act
        response = client.post("/run", json=request_body)

        # Assert
        assert response.status_code == 400
        assert expected_error in response.json()["error"]


class TestRiskScoreClamping:
    def test_clamps_at_upper_boundary(self):
        # Arrange
        request_body = {
            "flow": {
                "id": "clamp_test",
                "steps": [
                    {
                        "type": "task",
                        "task": "riskCheck",
                        "id": "risk",
                        "input": {"amount": 150000, "country": "IL"},
                    }
                ],
            },
            "context": {},
        }

        # Act
        response = client.post("/run", json=request_body)

        # Assert
        assert response.status_code == 200
        assert response.json()["context"]["risk"]["riskScore"] == 10
```

- [ ] **Step 3: Run all tests**

Run: `pytest tests/ -v`
Expected: all passed

- [ ] **Step 4: Commit**

```bash
git add tests/test_flow_happy_path.py tests/test_flow_invalid.py
git commit -m "Add integration tests for happy path and invalid flows"
```
