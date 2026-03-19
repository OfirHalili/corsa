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
