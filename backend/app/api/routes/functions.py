from fastapi import APIRouter

from app.schemas.functions import FunctionsResponse
from app.services.functions import list_functions

router = APIRouter(prefix="/api", tags=["functions"])


@router.get("/functions", response_model=FunctionsResponse)
def get_functions() -> FunctionsResponse:
    return FunctionsResponse(functions=list_functions())
