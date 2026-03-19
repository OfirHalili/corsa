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
