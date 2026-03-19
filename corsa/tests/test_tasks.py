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
