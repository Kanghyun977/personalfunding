# 패키지 구조도 (wishmoa, Python/FastAPI)

- 작성: 아키 (2026-12-11), `/npd:design` Phase 2/Step 3-3 1단계 결과  
- 대상: `member` · `funding` · `share` 3개 서비스. 모두 Layered Architecture + DIP(Dependency Inversion Principle, 의존성 역전 원칙)  
- 기준: `python-layered-architecture-guide.md` §3 표준 구조, 공통 규약 `docs/design/class/common-base.puml`  
- 상태: 1단계 초안. 서비스별 파일 · 클래스 이름은 내부 시퀀스(`docs/design/sequence/inner/`)에서 가져옴.  
  2단계 서비스별 클래스 설계가 끝나면 3단계(통합 · 검증)에서 이 문서를 확정본으로 갱신함  
- v0.1에는 AI 서비스 없음(PRD WN-07). 추천 금액은 정해진 계산 규칙(FR-14)이므로 `funding` domain 규칙에 둠

---

## 1. 공통 요소 (common-base.puml 요약)

| # | 공통 요소 | 파일 | 사용 | 근거 |
|---|----------|------|------|------|
| 1 | 계층 공통 오류 `{Service}Error`(code · message · status_code) | application/models.py | 3개 | 가이드 §5.2 |
| 2 | `ErrorResponse` · `ErrorDetail` · `CamelModel`(camelCase DTO 기반) | application/models.py | 3개 | API 공통 |
| 3 | 오류 → 응답 변환 `error_handlers`, `no-store` 헤더 `response_headers` | presentation/errors.py | 3개 | API 에러 표준 |
| 4 | `current_member_id`(X-Member-Id), `InternalTokenGuard`(X-Internal-Token) | presentation/security.py | 3개 | API |
| 5 | 설정 로딩 `Settings` · `load_settings` | infrastructure/settings.py | 3개 | 설정 저장소 |
| 6 | `ClockPort` · `UnitOfWorkPort` · `ActivityLogPort`, `ActivityLogEntry` | application/ports.py | 아래 참고 | 시퀀스 |
| 7 | 내부 호출 기반 `InternalHttpClient`(토큰 · 2초 · 재시도 1회) | infrastructure/internal_http.py | member · share | S1 · S2 |
| 8 | 로그 가림 `PersonalDataMaskingFilter` · `configure_logging` | infrastructure/logging_setup.py | 3개 | NFR-09 · 11 |

- 6번 사용 범위: Clock · UoW는 3개 서비스 모두(2단계 클래스 설계에서 member 탈퇴 · share 카드 저장에 필요해 추가),  
  ActivityLog는 funding · share (논리 아키텍처 4.3 측정 기록 형식)  
- 인증 토큰(JWT, JSON Web Token) 서명 · 만료 검증은 API Gateway가 수행함. 서비스는 `X-Member-Id`만 읽음  
  (member의 `TokenIssuerPort`는 발급만 하고 검증하지 않음)  
- UoW는 Unit of Work(여러 저장을 한 트랜잭션으로 묶는 단위)를 뜻함

---

## 2. 결정: 공통 라이브러리 패키지 vs 서비스별 복제

**결정: 서비스별 복제** (공통 라이브러리 패키지 `wishmoa-common`을 만들지 않음) [아키 판단]

| 기준 | 공통 라이브러리 패키지 | 서비스별 복제 (채택) |
|------|------------------------|----------------------|
| 배포 독립성 | 라이브러리 버전 변경 시 3개 서비스 동시 재배포 · 버전 맞춤 필요 | 서비스마다 따로 바꾸고 따로 배포 |
| 운영 비용 | 사설 패키지 저장소(예: AWS CodeArtifact) · 버전 정책 · 별도 CI 필요 | 추가 인프라 없음 |
| 중복 규모 | - | 서비스당 약 150 ~ 250줄 추정(오류 · 처리기 · 보안 · 설정 · 로깅 · 내부 호출) |
| 실제 공통성 | 포트 사용 범위가 서로 다름(ActivityLog는 funding · share만, 내부 호출은 member · share만) | 필요한 요소만 골라 복제 |
| 규약 차이 | 서비스별 오류 코드 값이 달라 공통 코드에 분기 필요 | 각 서비스가 자기 API 명세 값을 그대로 씀 |
| 가이드 | - | 클래스 설계 가이드 1단계: "각 서비스는 import 없이 자기 models.py에 동일 규약을 직접 정의" |

- 근거 요약: 팀 규모 · 시범 운영 규모(지인 모임 20 ~ 30개, 첫해 약 1,270건)에서 라이브러리 버전 관리 비용이  
  중복 비용보다 큼(YAGNI, You Aren't Gonna Need It — 지금 필요 없는 구조는 만들지 않음)  
- 복제 일관성 유지 방법: `common-base.puml`을 기준 규약으로 두고, 공통 요소 테스트(오류 응답 모양 · 마스킹 패턴 ·  
  내부 토큰 비교)를 서비스마다 같은 이름으로 둠(`tests/test_common_contract.py`)  
- 다시 검토하는 신호: ① 서비스가 4개 이상으로 늘어남(확장 단계 AI 서비스 등) ② 공통 요소 결함이 같은 원인으로  
  2회 이상 여러 서비스에 각각 고쳐짐 ③ 마스킹 패턴을 서비스마다 다르게 고친 흔적 발견. 이때 공통 패키지 전환 검토

---

## 3. 서비스 공통 골격

```
{service-name}/
├─ app/
│  ├─ __init__.py
│  ├─ domain/                    순수 업무 규칙, 외부 의존 없음
│  │  ├─ __init__.py
│  │  └─ {영역}_rules.py          도메인 규칙 함수 · 값 객체
│  ├─ application/
│  │  ├─ __init__.py
│  │  ├─ models.py                {Service}Error, CamelModel, ErrorResponse(, ErrorDetail), 요청 · 응답 DTO,
│  │  │                           ActivityLogEntry(funding · share)
│  │  ├─ ports.py                 {역할}Port (Protocol + @abstractmethod)
│  │  └─ {영역}_service.py         업무 흐름(생성자 인자는 포트 타입만)
│  ├─ infrastructure/
│  │  ├─ __init__.py
│  │  ├─ settings.py              Settings, load_settings
│  │  ├─ logging_setup.py         PersonalDataMaskingFilter, configure_logging
│  │  ├─ internal_http.py         InternalHttpClient, InternalResponse, InternalCallError (member · share)
│  │  └─ {기술}_{역할}.py          포트 구현 어댑터
│  ├─ presentation/
│  │  ├─ __init__.py
│  │  ├─ api.py                   create_app(service=None, guard=None), 라우터 등록
│  │  ├─ errors.py                register_error_handlers, add_no_store_header
│  │  ├─ security.py              current_member_id, InternalTokenGuard
│  │  └─ {영역}_api.py             경로 함수(Router)
│  └─ bootstrap.py                설정 로딩 → 로깅 → 어댑터 생성 → 서비스 조립
├─ tests/
│  ├─ test_common_contract.py     공통 규약(오류 응답 · 마스킹 · 내부 토큰) 검증
│  ├─ test_{영역}_service.py       포트 모양 가짜 주입
│  └─ test_presentation.py        create_app(가짜 서비스) 검증
├─ run_api.py                     uvicorn 실행 진입 스크립트(presentation만 호출)
├─ pyproject.toml
└─ Dockerfile                     이미지 이름 pf/wishmoa-{service-name}
```

- 계층 폴더는 위 5개(domain · application · infrastructure · presentation · bootstrap.py)로 고정. 파일이 커지면  
  계층 폴더 안에서만 나눔(가이드 §3)  
- 경로 함수 모듈 이름은 `{영역}_api.py`, PlantUML 클래스 이름은 `{영역}Router <<module>>`로 통일  
- 주기 작업 진입은 별도 프로세스가 아니라 `/internal/v1/.../jobs/...` 경로로 받음(시퀀스 기준).  
  따라서 실행 스크립트는 `run_api.py` 1개

---

## 4. 서비스별 패키지 구조

### 4.1 member (카카오 로그인 · 자체 토큰 발급 · 탈퇴)

```
member/
├─ app/
│  ├─ domain/
│  │  └─ member_rules.py           회원 규칙(닉네임 · 이동 화면 결정 등)
│  ├─ application/
│  │  ├─ models.py                 MemberError, CamelModel, ErrorResponse, ErrorDetail, 로그인 · 탈퇴 DTO
│  │  ├─ ports.py                  KakaoAuthPort, MemberRepositoryPort, TokenIssuerPort,
│  │  │                            FundingClientPort, PendingDeletionRepositoryPort, UnitOfWorkPort, ClockPort
│  │  ├─ auth_service.py           AuthService
│  │  ├─ withdrawal_service.py     WithdrawalService
│  │  └─ deletion_retry_service.py DeletionRetryService
│  ├─ infrastructure/
│  │  ├─ settings.py
│  │  ├─ logging_setup.py
│  │  ├─ internal_http.py
│  │  ├─ system_clock.py           SystemClock → ClockPort
│  │  ├─ sql_unit_of_work.py       SqlUnitOfWork → UnitOfWorkPort (탈퇴: 회원 삭제 + 삭제 대기 등록)
│  │  ├─ kakao_oauth_gateway.pyKakaoOAuthGateway → KakaoAuthPort
│  │  ├─ jwt_token_issuer.py       JwtTokenIssuer → TokenIssuerPort
│  │  ├─ http_funding_client.py    HttpFundingClient → FundingClientPort (InternalHttpClient 사용)
│  │  ├─ postgres_member_repository.py            PostgresMemberRepository → MemberRepositoryPort
│  │  └─ postgres_pending_deletion_repository.py  PostgresPendingDeletionRepository → PendingDeletionRepositoryPort
│  ├─ presentation/
│  │  ├─ api.py
│  │  ├─ errors.py
│  │  ├─ security.py
│  │  ├─ auth_api.py               AuthRouter: POST /api/v1/members/auth/kakao
│  │  ├─ member_api.py             MemberRouter: DELETE /api/v1/members/me
│  │  └─ job_api.py                JobRouter: POST /internal/v1/members/jobs/deletion-retry
│  └─ bootstrap.py
├─ tests/
├─ run_api.py
├─ pyproject.toml
└─ Dockerfile
```

- 공통 요소 사용: 1 ~ 5, ClockPort · UnitOfWorkPort(6 일부), 7, 8 (ActivityLog 포트 없음 — 시퀀스에 없음)

### 4.2 funding (펀딩 · 참여 신고 · 받을 곳 · 정정 · 주기 작업)

```
funding/
├─ app/
│  ├─ domain/
│  │  ├─ funding_rules.py          funding 도메인 규칙(상태 · 목표 금액 · 마감 · 추천 금액 계산 FR-14)
│  │  ├─ participation_rules.py    참여 도메인 규칙(신고 · 합계 · 정정 기간)
│  │  └─ receiver_rules.py         수취정보 도메인 규칙(받을 곳 형식 · 노출 조건 · 보관 기한)
│  ├─ application/
│  │  ├─ models.py                 FundingError, CamelModel, ErrorResponse(missing_fields), ActivityLogEntry,
│  │  │                            주인공용 Funding* · 친구용 Invitation* DTO(분리, NFR-10)
│  │  ├─ ports.py                  FundingRepositoryPort, ReportRepositoryPort, ReceiverRepositoryPort,
│  │  │                            PolicyConfigPort, KeyCipherPort, EditTokenPort, TokenGeneratorPort,
│  │  │                            ClockPort, UnitOfWorkPort, ActivityLogPort
│  │  ├─ funding_service.py        FundingService
│  │  ├─ funding_query_service.py  FundingQueryService
│  │  ├─ invitation_service.py     InvitationService
│  │  ├─ participation_service.py  ParticipationService
│  │  ├─ correction_service.py     CorrectionService
│  │  ├─ receiver_service.py       ReceiverService
│  │  ├─ funding_job_service.py    FundingJobService
│  │  └─ funding_retention_service.py  FundingRetentionService
│  ├─ infrastructure/
│  │  ├─ settings.py
│  │  ├─ logging_setup.py
│  │  ├─ system_clock.py           SystemClock → ClockPort
│  │  ├─ sql_unit_of_work.py       SqlUnitOfWork → UnitOfWorkPort
│  │  ├─ sql_funding_repository.py      SqlFundingRepository → FundingRepositoryPort
│  │  ├─ sql_report_repository.py       SqlReportRepository → ReportRepositoryPort
│  │  ├─ sql_receiver_repository.py     SqlReceiverRepository → ReceiverRepositoryPort
│  │  ├─ sql_activity_log_repository.py SqlActivityLogRepository → ActivityLogPort
│  │  ├─ config_store_policy_config.py  ConfigStorePolicyConfig → PolicyConfigPort
│  │  ├─ key_management_cipher.py       KeyManagementCipher → KeyCipherPort
│  │  ├─ hmac_edit_token_signer.py      HmacEditTokenSigner → EditTokenPort
│  │  └─ secure_token_generator.py      SecureTokenGenerator → TokenGeneratorPort
│  ├─ presentation/
│  │  ├─ api.py
│  │  ├─ errors.py
│  │  ├─ security.py
│  │  ├─ funding_api.py            FundingRouter: 주인공용 /api/v1/fundings/** 14개 (받을 곳 저장 포함)
│  │  ├─ invitation_api.py         InvitationRouter: 친구용 /api/v1/invitations/{inviteToken}/** 7개
│  │  └─ internal_api.py           InternalRouter: 서비스 간 · 운영자 · 주기 작업 /internal/v1/fundings/** 10개
│  └─ bootstrap.py
├─ tests/
├─ run_api.py
├─ pyproject.toml
└─ Dockerfile
```

- 공통 요소 사용: 1 ~ 6, 8 (내부 호출 클라이언트 없음 — funding은 호출받기만 함)  
- Router 모듈은 API 명세 `x-controller` 기준 3개. 이전 초안의 `receiver_api.py` · `job_api.py`는  
  각각 `funding_api.py` · `internal_api.py`로 합침(통합 검증 Phase 2/Step 3)  
- 어댑터 접두어는 funding 시퀀스 표기(`Sql*`)를 따름. member · share는 `Postgres*`

### 4.3 share (초대 문구 · 공유 기록 · 미리보기 · 사진 · 마무리 카드)

```
share/
├─ app/
│  ├─ domain/
│  │  ├─ photo_rules.py            사진 규칙(형식 · 크기)
│  │  ├─ closing_card_rules.py     마무리 카드 규칙(종료 후에만 · 문구 선택)
│  │  ├─ preview_rules.py          미리보기 규칙(금액 없는 메타)
│  │  └─ cleanup_rules.py          사진 정리 규칙(참조 없는 사진 판정)
│  ├─ application/
│  │  ├─ models.py                 ShareError, CamelModel, ErrorResponse, ErrorDetail, ActivityLogEntry, DTO
│  │  ├─ ports.py                  ContentSettingsPort, FundingQueryPort, PhotoRepositoryPort,
│  │  │                            ClosingCardRepositoryPort, PhotoStoragePort, ImageProcessorPort,
│  │  │                            CdnInvalidationPort, ActivityLogPort, UnitOfWorkPort, ClockPort
│  │  ├─ message_service.py        MessageService(초대 문구 · 인사 문구 설정값 조회)
│  │  ├─ share_event_service.py    ShareEventService
│  │  ├─ preview_service.py        PreviewService
│  │  ├─ photo_service.py          PhotoService
│  │  ├─ closing_card_service.py   ClosingCardService
│  │  └─ photo_cleanup_service.py  PhotoCleanupService
│  ├─ infrastructure/
│  │  ├─ settings.py
│  │  ├─ logging_setup.py
│  │  ├─ internal_http.py
│  │  ├─ http_funding_client.py    HttpFundingClient → FundingQueryPort (InternalHttpClient 사용)
│  │  ├─ system_clock.py           SystemClock → ClockPort
│  │  ├─ sql_unit_of_work.py       SqlUnitOfWork → UnitOfWorkPort (마무리 카드 저장)
│  │  ├─ parameter_store_content_settings.py  ParameterStoreContentSettings · FileContentSettings → ContentSettingsPort
│  │  ├─ postgres_photo_repository.py   PostgresPhotoRepository → PhotoRepositoryPort
│  │  ├─ postgres_closing_card_repository.py  PostgresClosingCardRepository → ClosingCardRepositoryPort
│  │  ├─ postgres_activity_log_repository.py  PostgresActivityLogRepository → ActivityLogPort
│  │  ├─ s3_photo_storage.py       S3PhotoStorage → PhotoStoragePort
│  │  ├─ pillow_image_processor.py PillowImageProcessor → ImageProcessorPort
│  │  └─ cloudfront_invalidator.py CloudFrontInvalidator → CdnInvalidationPort
│  ├─ presentation/
│  │  ├─ api.py
│  │  ├─ errors.py
│  │  ├─ security.py
│  │  ├─ message_api.py            MessageRouter: GET /api/v1/share/invite-messages, /closing-card-phrases
│  │  ├─ share_event_api.py        ShareEventRouter: POST /api/v1/share/events
│  │  ├─ preview_api.py            PreviewRouter: GET /api/v1/share/previews/{inviteToken}
│  │  ├─ photo_api.py              PhotoRouter: POST /api/v1/share/photos
│  │  ├─ closing_card_api.py       ClosingCardRouter: PUT · GET 마무리 카드
│  │  └─ job_api.py                JobRouter: POST /internal/v1/share/jobs/photo-cleanup
│  └─ bootstrap.py
├─ tests/
├─ run_api.py
├─ pyproject.toml
└─ Dockerfile
```

- 공통 요소 사용: 1 ~ 8 전부 (6번: ClockPort · UnitOfWorkPort · ActivityLogPort)
- `message_service.py` · `message_api.py`는 내부 시퀀스가 없는 설정값 조회 API(초대 문구 · 인사 문구) 담당.
  클래스 이름은 2단계 share 설계에서 `MessageService` · `MessageRouter`로 확정

---

## 5. 의존 규칙 (3개 서비스 공통)

| 계층 | import 가능 | import 금지 |
|------|-------------|-------------|
| domain | 표준 라이브러리 | app 내부 다른 계층, 외부 기술 |
| application | domain, pydantic | infrastructure, presentation, psycopg · httpx · boto3 · Pillow · PyJWT 등 실행 기술 |
| infrastructure | application(DTO · 포트), domain, 외부 라이브러리 | presentation |
| presentation | application(DTO · 서비스), FastAPI | infrastructure 구현체(bootstrap 경유) |
| bootstrap.py | 모든 계층 | - |

- 서비스 간 코드 import 금지. 다른 서비스 데이터는 `/internal/v1/...` HTTP로만 받음(논리 아키텍처 5.1)  
- 자동 점검(가이드 §7.1): `app/application`, `app/domain`에서 외부 기술 import 검색 결과 0건, `app/presentation`에서  
  `infrastructure` 검색 결과 0건

---

## 6. 2단계 설계자 확인 사항 (API 명세 간 차이, 이번 단계에서 수정하지 않음)

| # | 차이 | 현재 처리 |
|---|------|-----------|
| 1 | 검증 실패 코드: funding `VALIDATION_FAILED`, member · share `VALIDATION_FAILED` | 2026-12-11 클로니가 funding-api.yaml을 고쳐 세 API 모두 같은 코드로 통일함(해결) |
| 2 | 내부 토큰 불일치: funding `INTERNAL_TOKEN_INVALID`, member · share `UNAUTHORIZED` | 통합 검증(Phase 2/Step 3)에서 member · share API에 `InternalUnauthorized`(`INTERNAL_TOKEN_INVALID`)를 추가해 통일함(해결) |
| 3 | 오류 응답 선택 필드: funding `missingFields`, member · share `details` | 각 서비스 `ErrorResponse`에 자기 필드만 둠 |
| 4 | 429 코드: funding `TOO_MANY_REQUESTS`, member · share `TOO_MANY_REQUESTS` | 2026-12-11 클로니가 funding-api.yaml을 고쳐 세 API 모두 같은 코드로 통일함(해결) |
| 5 | 측정 기록 어댑터: funding `SqlActivityLogRepository`, share `PostgresActivityLogRepository` | 시퀀스 표기 따름 |

- 1 ~ 4는 웹 앱이 `code`로 안내 문구를 고르므로 통일하면 프론트엔드 분기가 줄어듦. 1 · 2 · 4는 통일 완료,  
  3은 서비스별 선택 필드라 그대로 둠 [아키 판단]  
- 통합 검증 결과 전체는 `docs/design/sequence/api-sequence-traceability.md` 8장 참고
