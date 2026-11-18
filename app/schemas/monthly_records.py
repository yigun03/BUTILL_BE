from datetime import date
from uuid import UUID

from pydantic import Field, field_validator

from app.schemas.analyses import Model, Money

MAX_RECORDS = 36


class MonthlyRecordInput(Model):
    month: date
    sales: Money
    ingredient_cost: Money = 0
    fixed_cost: Money = 0
    irregular_cost: Money = 0

    @field_validator("month")
    @classmethod
    def first_day(cls, value: date) -> date:
        if value.day != 1 or not 2000 <= value.year <= 2100:
            raise ValueError("실적 월은 2000~2100년의 해당 월 첫날로 입력하세요.")
        return value


class MonthlyRecordsSave(Model):
    records: list[MonthlyRecordInput] = Field(default_factory=list, max_length=MAX_RECORDS)

    @field_validator("records")
    @classmethod
    def unique_months(cls, records: list[MonthlyRecordInput]) -> list[MonthlyRecordInput]:
        months = [r.month for r in records]
        if len(months) != len(set(months)):
            raise ValueError("같은 달 실적을 두 번 입력할 수 없습니다.")
        return records


class MonthlyRecord(MonthlyRecordInput):
    net_cashflow: int


class MonthlyRecordsResponse(Model):
    store_id: UUID
    records: list[MonthlyRecord]
    basis: str = "지난 달 실제 매출·지출입니다. 금액은 원 단위 정수입니다."
