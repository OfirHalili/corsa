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
