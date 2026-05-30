from pydantic import BaseModel


class FunctionItem(BaseModel):
    id: str
    name: str
    description: str
    functionType: str
    params: dict[str, str]


class FunctionsResponse(BaseModel):
    functions: list[FunctionItem]
