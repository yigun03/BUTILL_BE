import os
import unittest
from datetime import date
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.dependencies.auth import get_repository
from app.errors import DomainError
from app.main import app
from app.schemas.monthly_records import MonthlyRecordsSave
from app.services import monthly_records as service

STORE = uuid4()
TODAY = date(2026, 11, 17)


class FakeRepo:
    """monthly_records 서비스가 쓰는 SupabaseRepository 메서드만 흉내 낸다."""

    def __init__(self, own: bool = True) -> None:
        self.own = own
        self.rows: list[dict] = []

    def owned_store(self, store_id: UUID) -> dict:
        if not self.own:
            raise DomainError("NOT_FOUND", "매장을 찾을 수 없거나 접근할 수 없습니다.")
        return {"id": str(store_id)}

    def request(self, method: str, table: str, params: dict | None = None, data: dict | None = None) -> list[dict]:
        assert table == "monthly_records"
        if method == "GET":
            return sorted((dict(r) for r in self.rows), key=lambda r: r["month"])
        if method == "POST":
            self.rows.append(dict(data))
            return [dict(data)]
        if method == "DELETE":
            self.rows = []
            return []
        raise AssertionError(method)


def save(*records: dict) -> MonthlyRecordsSave:
    return MonthlyRecordsSave(records=list(records))


class MonthlyRecordsTest(unittest.TestCase):
    def test_save_replaces_all_and_sorts(self) -> None:
        repo = FakeRepo()
        service.save_monthly_records(repo, STORE, save({"month": date(2026, 6, 1), "sales": 1}), TODAY)
        res = service.save_monthly_records(repo, STORE, save(
            {"month": date(2026, 11, 1), "sales": 17_500_000, "ingredient_cost": 7_500_000, "fixed_cost": 11_000_000},
            {"month": date(2026, 7, 1), "sales": 21_500_000, "ingredient_cost": 10_200_000, "fixed_cost": 11_000_000,
             "irregular_cost": 1_500_000},
        ), TODAY)
        self.assertEqual([r.month for r in res.records], [date(2026, 7, 1), date(2026, 11, 1)])
        self.assertEqual([r.net_cashflow for r in res.records], [-1_200_000, -1_000_000])
        self.assertEqual(len(repo.rows), 2)

    def test_current_month_ok_future_rejected(self) -> None:
        repo = FakeRepo()
        service.save_monthly_records(repo, STORE, save({"month": date(2026, 11, 1), "sales": 1}), TODAY)
        with self.assertRaises(DomainError) as ctx:
            service.save_monthly_records(repo, STORE, save({"month": date(2026, 12, 1), "sales": 1}), TODAY)
        self.assertEqual(ctx.exception.code, "FUTURE_MONTH")
        self.assertEqual(len(repo.rows), 1)  # 거절되면 기존 실적을 지우지 않는다

    def test_other_users_store(self) -> None:
        with self.assertRaises(DomainError) as ctx:
            service.get_monthly_records(FakeRepo(own=False), STORE)
        self.assertEqual(ctx.exception.code, "NOT_FOUND")

    def test_validation(self) -> None:
        for bad in ({"month": date(2026, 6, 2), "sales": 1}, {"month": date(2026, 6, 1), "sales": -1},
                    {"month": date(2026, 6, 1), "sales": 1.5}, {"month": date(2026, 6, 1)}):
            with self.assertRaises(ValidationError):
                save(bad)
        with self.assertRaises(ValidationError):
            save({"month": date(2026, 6, 1), "sales": 1}, {"month": date(2026, 6, 1), "sales": 2})

    def test_routes(self) -> None:
        paths = app.openapi()["paths"]
        self.assertEqual(set(paths["/api/v1/stores/{store_id}/monthly-records"]), {"get", "put"})
        with patch.dict(os.environ, {"BUTILL_ANALYSIS_ONLY": "1"}), TestClient(app) as http:
            self.assertEqual(http.get(f"/api/v1/stores/{STORE}/monthly-records").status_code, 401)

    def test_future_month_is_422(self) -> None:
        # 앞으로의 달은 입력 오류(422)로 돌려준다. 매핑이 없으면 503(서버 오류)이 된다
        app.dependency_overrides[get_repository] = lambda: FakeRepo()
        self.addCleanup(app.dependency_overrides.clear)
        with patch.dict(os.environ, {"BUTILL_ANALYSIS_ONLY": "1"}), TestClient(app) as http:
            res = http.put(f"/api/v1/stores/{STORE}/monthly-records",
                           json={"records": [{"month": "2099-01-01", "sales": 1}]})
        self.assertEqual(res.status_code, 422)
        self.assertEqual(res.json()["code"], "FUTURE_MONTH")


if __name__ == "__main__":
    unittest.main()
