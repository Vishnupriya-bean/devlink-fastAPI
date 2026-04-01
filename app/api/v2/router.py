from fastapi import APIRouter, Query
from typing import Annotated

api_router_v2 = APIRouter()

# foo endpoint — /api/v2/portfolio/foo showing query param basics
@api_router_v2.get("/portfolio/foo", summary="Foo endpoint", operation_id="foo")
async def foo_endpoint(
    name: Annotated[str, Query(min_length=1, max_length=50)] = "World",
    repeat: Annotated[int, Query(ge=1, le=10)] = 1
):
    # Shows Annotated + Query + validations (min_length, ge, le) on simple params
    return {"message": f"Hello {name}! " * repeat}