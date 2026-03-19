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
