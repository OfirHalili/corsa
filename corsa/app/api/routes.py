from fastapi import APIRouter

from app.engine.executor import run_flow
from app.models.schemas import RunRequest

router = APIRouter()


@router.post("/run")
async def run_endpoint(request: RunRequest):
    result = run_flow(request.flow.model_dump(), request.context)
    return result
