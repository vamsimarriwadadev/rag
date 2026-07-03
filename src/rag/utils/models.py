from typing import Any
from pydantic import BaseModel

class StandardResponse(BaseModel):
    status: str
    response: str
    data: Any
