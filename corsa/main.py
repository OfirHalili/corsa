from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.models.schemas import FlowExecutionError

app = FastAPI()


@app.exception_handler(FlowExecutionError)
async def flow_execution_error_handler(request: Request, error: FlowExecutionError):
    return JSONResponse(status_code=400, content={"error": error.message})


app.include_router(router)
