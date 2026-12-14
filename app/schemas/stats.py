from decimal import Decimal

from pydantic import BaseModel


class CategoryStats(BaseModel):
    category_id: int
    category_name: str
    total: Decimal
    count: int


class MonthlyStats(BaseModel):
    year: int
    month: int
    total: Decimal
    count: int
    by_category: list[CategoryStats]
