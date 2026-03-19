from typing import Any


class NotifyTask:
    def execute(self, task_input: dict[str, Any]) -> dict[str, Any]:
        team = task_input.get("team", "standard")
        return {"notified": True, "team": team}
