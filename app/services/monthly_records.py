from datetime import date, datetime
from uuid import UUID

from app.database.persistence import SupabaseRepository
from app.errors import DomainError
from app.schemas.monthly_records import MonthlyRecord, MonthlyRecordsResponse, MonthlyRecordsSave
from app.services.price_collection import KST

FIELDS = ("sales", "ingredient_cost", "fixed_cost", "irregular_cost")


def this_month(today: date | None = None) -> date:
    day = today or datetime.now(KST).date()
    return day.replace(day=1)


def to_record(row: dict) -> MonthlyRecord:
    values = {key: int(row.get(key) or 0) for key in FIELDS}
    net = values["sales"] - values["ingredient_cost"] - values["fixed_cost"] - values["irregular_cost"]
    return MonthlyRecord(month=date.fromisoformat(str(row["month"])[:10]), **values, net_cashflow=net)


def get_monthly_records(repo: SupabaseRepository, store_id: UUID) -> MonthlyRecordsResponse:
    repo.owned_store(store_id)
    rows = repo.request("GET", "monthly_records", {"store_id": f"eq.{store_id}", "select": "*", "order": "month.asc"})
    return MonthlyRecordsResponse(store_id=store_id, records=[to_record(r) for r in rows])


def save_monthly_records(repo: SupabaseRepository, store_id: UUID, data: MonthlyRecordsSave,
                         today: date | None = None) -> MonthlyRecordsResponse:
    # 실적은 이미 지났거나 진행 중인 달만 받는다(앞으로의 달은 경영정보 예측으로 계산)
    future = [r.month.isoformat() for r in data.records if r.month > this_month(today)]
    if future:
        raise DomainError("FUTURE_MONTH", "앞으로의 달은 실적으로 저장할 수 없습니다: " + ", ".join(future))
    repo.owned_store(store_id)
    repo.request("DELETE", "monthly_records", {"store_id": f"eq.{store_id}"})
    for record in sorted(data.records, key=lambda r: r.month):
        repo.request("POST", "monthly_records", data={"store_id": str(store_id), **record.model_dump(mode="json")})
    return get_monthly_records(repo, store_id)
