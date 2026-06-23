from pydantic import BaseModel
from datetime import datetime

class ProductionRecord(BaseModel):
    machine_id: str
    timestamp: datetime

    planned_time: float
    operating_time: float

    total_units: int
    good_units: int
    defective_units: int

class User(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str
