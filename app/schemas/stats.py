from decimal import Decimal
from pydantic import BaseModel


class MonthlyStats(BaseModel):
    year: int
    month: int
    total: Decimal
    count: int