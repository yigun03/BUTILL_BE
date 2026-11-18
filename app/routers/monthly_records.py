from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.database.persistence import SupabaseRepository
from app.dependencies.auth import get_repository
from app.schemas.monthly_records import MonthlyRecordsResponse, MonthlyRecordsSave
from app.services import monthly_records as service

router = APIRouter()
Repo = Annotated[SupabaseRepository, Depends(get_repository)]


@router.get("/{store_id}/monthly-records", response_model=MonthlyRecordsResponse, summary="월별 실적(지난 달 실제 매출·지출)")
def get_monthly_records(store_id: UUID, repo: Repo) -> MonthlyRecordsResponse:
    return service.get_monthly_records(repo, store_id)


@router.put("/{store_id}/monthly-records", response_model=MonthlyRecordsResponse, summary="월별 실적 저장(전체 교체)")
def save_monthly_records(store_id: UUID, data: MonthlyRecordsSave, repo: Repo) -> MonthlyRecordsResponse:
    return service.save_monthly_records(repo, store_id, data)
