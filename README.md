# BUTILL_BE

소상공인 경영 리스크 관리 서비스 **버틸(BUTILL)**의 백엔드 API 서버입니다.
음식점·카페의 보유자금, 매출, 비용으로 월별 현금흐름과 자금이 버티는 기간(Cash Runway)을 계산하고, 위험을 근거와 함께 알려 줍니다.

- 팀 저장소: [BUTILL/BUTILL_BE](https://github.com/BUTILL/BUTILL_BE)
- 웹 화면: [BUTILL/BUTILL_WEB](https://github.com/BUTILL/BUTILL_WEB)

## 주요 기능

- **현금흐름·Runway 분석**: 1~12개월의 월별 잔액, 자금이 처음 부족해지는 달, 위험 코드·발생 월·금액을 계산합니다.
- **시나리오 비교**: 매출·비용 조건을 바꾼 시나리오를 최대 5개까지 기본 조건과 비교합니다.
- **매장·경영정보 저장**: 매장, 경영정보, 분석 결과, 시나리오, 월별 실적을 사용자별로 저장합니다.
- **원재료 가격**: aT(KAMIS) 서울 소매가격과 1주 전 대비 변동, 매장 지출에 미치는 영향을 보여 줍니다.
- **세무 일정·알림**: 세금 설정에 맞는 신고·납부 일정과 앱 안에서 볼 알림 목록을 만듭니다. 세액 계산과 알림 발송은 하지 않습니다.
- **지원사업**: 기업마당 공고 중 서울 소상공인이 볼 만한 마감 전 공고를 골라 줍니다.

## 기술 스택

| 구분 | 사용 |
|---|---|
| 언어 | Python 3.11 이상 |
| 웹 | FastAPI, uvicorn, Pydantic |
| DB·인증 | Supabase (PostgreSQL, Auth, RLS) |
| 외부 데이터 | 공공데이터포털 aT 일별 도·소매 가격, 기업마당 지원사업정보 |
| 테스트·CI | unittest, GitHub Actions |

## 로컬 실행

```bash
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env             # 값 채우기
uvicorn app.main:app --reload
```

- API 문서(Swagger): http://localhost:8000/docs
- 상태 확인: `GET /health` → `{"status": "ok"}` (DB 연결까지 확인하지는 않습니다)

### DB 없이 계산만 실행

`BUTILL_ANALYSIS_ONLY=1`이면 Supabase 설정 없이 서버가 뜨고, 분석 미리보기와 시나리오 비교를 쓸 수 있습니다.

```powershell
$env:BUTILL_ANALYSIS_ONLY = "1"
uvicorn app.main:app --reload
```

Swagger에서 `examples/analysis.json`, `examples/comparison.json`을 요청 본문에 붙여 넣어 확인합니다.

### 환경변수

| 키 | 설명 |
|---|---|
| `SUPABASE_URL` | Supabase 프로젝트 주소 |
| `SUPABASE_KEY` | **publishable 또는 anon 키만** 씁니다. secret/service_role 키는 사용자 API에서 거부합니다 |
| `SUPABASE_SERVICE_KEY` | 원재료 가격 수집 작업 전용 키. 웹 서버에는 넣지 않습니다 |
| `BUTILL_ANALYSIS_ONLY` | `1`이면 DB 설정 없이 실행. 기본값 `0` |
| `BUTILL_CORS_ORIGINS` | 허용할 웹·앱 주소, 쉼표로 구분. 기본값 `https://localhost` |
| `DATA_GO_KR_SERVICE_KEY` | 공공데이터포털 인증키 (원재료 가격) |
| `BIZINFO_API_KEY` | 기업마당 인증키 (지원사업) |
| `SEOUL_OPENAPI_KEY` | 서울 열린데이터광장 인증키 (상권 데이터용, 아직 이 데이터를 쓰는 API는 없습니다) |

실제 값은 `.env`에만 두고 커밋하지 않습니다. 웹을 로컬에서 함께 띄우려면 `BUTILL_CORS_ORIGINS`에 `http://localhost:5173`을 추가합니다.

## API

모든 경로 앞에 `/api/v1`이 붙습니다.

### 로그인 없이 사용

| 메서드 | 경로 | 기능 |
|---|---|---|
| POST | `/analyses/preview` | 현금흐름·Runway 미리보기 (저장하지 않음) |
| POST | `/scenarios/compare` | 시나리오 비교 (저장하지 않음) |
| GET | `/ingredient-prices` | 원재료 가격과 1주 변동 |
| GET | `/support-programs` | 서울 소상공인 지원사업 공고 |

### 로그인 필요

| 메서드 | 경로 | 기능 |
|---|---|---|
| GET, POST | `/stores` | 매장 목록, 등록 |
| GET, PATCH | `/stores/{store_id}` | 매장 조회, 수정 |
| GET, PUT | `/stores/{store_id}/finances` | 경영정보 조회, 저장 |
| GET, PUT | `/stores/{store_id}/monthly-records` | 월별 실적 조회, 전체 교체 |
| POST | `/stores/{store_id}/analyses` | 저장된 경영정보로 분석하고 결과 저장 |
| GET | `/stores/{store_id}/analyses/{analysis_id}` | 저장된 분석 조회 |
| POST | `/stores/{store_id}/scenarios` | 저장된 분석을 기준으로 시나리오 저장 |
| GET | `/stores/{store_id}/scenarios/{scenario_id}/comparison` | 저장된 비교 조회 |
| GET, PUT | `/stores/{store_id}/ingredient-costs` | 매장 원재료 단가와 지출·Runway 영향 |
| GET, PUT | `/stores/{store_id}/tax-settings` | 세금 설정과 다가오는 세무 일정 |
| GET, PUT | `/stores/{store_id}/preferences` | 알림·화면 설정 |
| GET | `/stores/{store_id}/notifications` | 앱 내 알림 목록 |

로그인은 앱과 웹이 Supabase Auth로 직접 하고, 요청에 `Authorization: Bearer <access_token>`을 보냅니다. 다른 사용자의 매장은 404로 응답합니다.

오류 본문은 `{"code": "...", "message": "..."}` 형식이며, 입력 검증 오류(422 `INVALID_INPUT`)에는 `fields`가 함께 옵니다.

## 계산 기준

- 금액은 원 단위 정수, 비율은 bps(1/10000) 정수로 다룹니다.
- 보유자금은 분석 시작 월 1일 기준이고, 수입과 지출은 월말에 정산합니다.
- 예비자금은 지출이 아닙니다. `현금잔액 - 예비자금 = 가용잔액`으로 따로 보여 줍니다.
- 외부 원재료 가격은 참고 정보이며 매장 식재료비에 자동 반영하지 않습니다.

자세한 기준은 [docs/mvp-api.md](docs/mvp-api.md)에 있습니다.

## 폴더 구조

```
app/
├── main.py          # 앱 생성, 라우터 등록, CORS, 공통 오류 처리
├── errors.py        # 도메인 예외
├── dependencies/    # 인증, 사용자별 저장소 주입
├── routers/         # 엔드포인트
├── schemas/         # 요청·응답 모델과 검증
├── services/        # 현금흐름·시나리오·가격·세무 일정 등 계산
├── database/        # Supabase와 외부 API 접근
└── jobs/            # 원재료 가격 수집 작업
supabase/migrations/ # DB 테이블·RLS 변경 SQL
tests/               # 단위·라우트 테스트
docs/                # 기능별 상세 문서
examples/            # Swagger 요청 예시
```

의존 방향은 `routers → services → database` 한쪽입니다.

## 원재료 가격 수집

조회 API는 DB에 저장된 가격만 읽습니다. 가격은 아래 작업이 최근 35일분을 받아 저장하며, 여러 번 실행해도 중복되지 않습니다.

```bash
python -m app.jobs.collect_prices
```

`SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `DATA_GO_KR_SERVICE_KEY`가 필요합니다.

## 테스트

```bash
python -m unittest discover -s tests -v
python -m pip check
```

테스트는 실제 외부 API를 호출하지 않습니다. 팀 저장소에서는 PR마다 GitHub Actions가 같은 테스트를 실행합니다.

## 문서

| 문서 | 내용 |
|---|---|
| [CONVENTION.md](CONVENTION.md) | 브랜치·커밋·코드·API 규칙, 용어집 |
| [TO_DECIDE.md](TO_DECIDE.md) | 팀에서 아직 정하지 않은 항목 |
| [docs/mvp-api.md](docs/mvp-api.md) | 분석 API와 계산 기준 |
| [docs/persistence-api.md](docs/persistence-api.md) | 매장·경영정보 저장과 접근 제어 |
| [docs/store-settings.md](docs/store-settings.md) | 세금 설정, 원재료 단가, 알림 |
| [docs/ingredient-prices.md](docs/ingredient-prices.md) | 원재료 가격 API와 수집 |
| [docs/support-programs.md](docs/support-programs.md) | 지원사업 공고와 거르는 기준 |
| [docs/supabase.md](docs/supabase.md) | Supabase 연결 |

## 라이선스

[MIT](LICENSE)
