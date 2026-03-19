# Corsa Flow Engine — Design Spec

## Overview

A FastAPI web service with one endpoint (`POST /run`) that executes a flow (a list of steps) against a context (a data dictionary). Returns the updated context and an execution trace.

## Stack

- Python + FastAPI
- Pydantic for request/response validation
- pytest for testing

## Project Structure

```
corsa/
├── app/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py            # POST /run endpoint
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── executor.py          # FlowExecutor - orchestrates step execution
│   │   ├── steps.py             # BaseStep, TaskStep, IfStep classes
│   │   └── path_resolver.py     # resolves $.x.y paths from context
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── registry.py          # TaskRegistry - maps task names to handlers
│   │   ├── risk_check.py        # RiskCheckTask handler
│   │   └── notify.py            # NotifyTask handler
│   └── models/
│       ├── __init__.py
│       └── schemas.py           # Pydantic models for request/response
├── tests/
│   ├── __init__.py
│   ├── test_flow_happy_path.py
│   └── test_flow_invalid.py
├── main.py                      # FastAPI app entrypoint
└── requirements.txt
```

## Architecture — Strategy/Command Pattern

### BaseStep (abstract)

Abstract base class with a single method: `execute(context, trace) -> context`.

### TaskStep

- Resolves input values using PathResolver (paths starting with `$.` are resolved from context, others are literals)
- Looks up the task handler from TaskRegistry
- Runs the handler, stores the result at `context[step.id or step.task]`
- Appends `{ id, type: "task", ok: true }` to the trace
- Trace `id` uses `step.id`, falling back to `step.task`

### IfStep

- Resolves left and right operands via PathResolver
- Evaluates the condition using an operator map: `==`, `!=`, `>`, `>=`, `<`, `<=`
- If a resolved operand is `None`, raises `FlowExecutionError`
- Executes the `then` or `else` branch by calling FlowExecutor recursively
- Empty or missing branch arrays are valid — they simply do nothing
- Appends `{ id, type: "if", branch: "then" | "else" }` to the trace
- Trace `id` uses `step.id`, falling back to `"if_<index>"` where index is the step's position

### StepFactory

Reads `step["type"]` and returns a `TaskStep` or `IfStep` instance. Raises `FlowExecutionError` for unknown types.

### FlowExecutor

- Takes a flow and context
- Iterates through `flow.steps`, uses StepFactory to create step objects
- Calls `step.execute(context, trace)` on each
- Returns `{ context, trace }`

## Task Handlers

Each task handler is a class with an `execute(input) -> output` method.

### RiskCheckTask

- Input: `{ amount: number, country: string }`
- Output: `{ riskScore: number }`
- Formula: `math.ceil(amount / 10000 + (1 if country == "IL" else 0))`
- Clamped to range 0-10

### NotifyTask

- Input: `{ team?: string }`
- Output: `{ notified: true, team: string }`
- Defaults `team` to `"standard"` if missing

## PathResolver

- If a value is a string starting with `$.` — split on `.`, walk the context dict to resolve the value
- Otherwise — return the literal value as-is
- Raises `FlowExecutionError` if a path cannot be resolved

## Validation & Error Handling

Validation happens at five points:

1. **Pydantic layer** — validates request body structure (`flow` with `id` and `steps`, `context` present)
2. **StepFactory** — rejects unknown step types
3. **TaskRegistry** — rejects unknown task names
4. **IfStep** — rejects unsupported operators
5. **PathResolver** — rejects unresolvable `$.` paths

All errors return HTTP 400 with `{ "error": "<clear message>" }` via a custom `FlowExecutionError` exception and a FastAPI exception handler.

## Data Flow

```
Request -> Pydantic validation -> FlowExecutor.run(flow, context)
  -> for each step:
      StepFactory.create(step_data)
      -> step.execute(context, trace)
          -> PathResolver for inputs
          -> TaskRegistry lookup (for TaskStep)
          -> store result in context
          -> append to trace
  -> return { context, trace }
```

## Testing

pytest with FastAPI TestClient. AAA pattern with comment markers.

### Happy path tests

1. **Transaction review flow** — the full example from the assignment (riskCheck + if + notify)
2. **Simple notify flow** — a single notify task with no if branching

Both assert context values and trace entries.

### Invalid case tests (parametrized)

- Unsupported operator (e.g. `"**"`) -> 400
- Unknown task name (e.g. `"unknownTask"`) -> 400
- Unresolvable path (e.g. `"$.missing.field"`) -> 400

### Edge case tests

- Risk score clamping at upper boundary (amount=150000 -> clamped to 10)

## Key Design Decisions

- **`math.ceil` for rounding** — the assignment says `round()`, but `round(2.25)` returns `2` in both Python and JavaScript, while the example output shows `riskScore: 3`. `math.ceil(2.25) = 3` matches the example. We prioritize matching the example output over the literal `round` wording. This means we always round up — a conservative approach for risk scoring.
- **Strategy/Command pattern** — each step type is a class, allowing clean separation and extensibility
- **Task registry as a dictionary** — simple mapping of task names to handler classes
- **Recursive execution for `if` branches** — `then`/`else` arrays are executed by calling FlowExecutor again
- **Duplicate context keys** — if two steps write to the same key (e.g., two `notify` tasks without `id`), the later one overwrites the earlier one. This is expected behavior.
- **Extra fields in request** — silently ignored (Pydantic default behavior)
