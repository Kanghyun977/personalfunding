## 리뷰 의견 (데브-백)
> 대상: `docs/design/high-level-architecture.md` 6장 · 8장, `class/package-structure.md`, `database/*-schema.md`  
> 기준: python-layered-architecture-guide.md(§5.8 · §6.1 · §7), python-comment-guide.md

### 조건부 승인
- 방향(FastAPI + Layered DIP, DB 행 잠금 · 멱등 키, 브로커 없음)은 구현 가능함. 아래 "높음" 2건을 6.1에 결정으로 적으면 승인

### 긍정적 평가
- 6.2 포트 이름(`KeyCipherPort` · `ImageProcessorPort` 등)과 `package-structure.md` 계층이 1:1로 맞아 바로 착수 가능
- 동시성을 분산 잠금 없이 `SELECT ... FOR UPDATE` + `ON CONFLICT (report_id) DO NOTHING` + `SKIP LOCKED`로 해결.
  funding-schema 4장에서 실제 PostgreSQL 16으로 멱등 · 조건부 종료를 실행 확인한 점이 신뢰도 높음
- 마감 비교를 DB 시각 기준, UTC 저장으로 고정해 Pod 시계 차이 문제 제거
- 6.3 자동 점검(application · domain 외부 기술 import 0건)과 필수 시험 4종이 명시됨
- CronJob `concurrencyPolicy: Forbid` + 조건부 UPDATE로 이중 실행 안전장치가 두 겹

### 개선 필요 사항
- [높음] 6.1.1: 동기/비동기 실행 모델 미정. psycopg 3는 funding만 적혀 있고 member · share 드라이버, 연결 풀,
  `async def` 여부가 없음. `async def` 경로에서 동기 psycopg · boto3 · Pillow를 부르면 이벤트 루프가 막힘.
  대안: 3개 서비스 공통으로 "psycopg 3 + psycopg_pool, 경로 함수는 `def`(스레드풀)" 또는
  "AsyncConnection + AsyncConnectionPool, boto3 · Pillow는 `run_in_threadpool`" 중 하나를 결정해 표에 기재.
  MVP 규모(하루 수십 건)면 동기 `def` 방식이 테스트 · 디버깅 단순해 권장. ORM 미사용(명시적 SQL)도 함께 명기
- [높음] 6.3 · 가이드 §5.8: 필수 시험 "동시 신고 50건 · 마감 경계 · SKIP LOCKED"는 가짜 주입으로 검증 불가.
  §5.8은 단위 시험만 다룸. 대안: 시험 계층에 통합 시험 추가 — pytest + testcontainers-python(PostgreSQL 16)로
  `Postgres*Repository` · `SqlUnitOfWork` 실제 DB 시험, 동시성은 스레드 50개 동시 커밋 후 합계 · 행 수 검증.
  CI(10장)에 Docker 실행 가능 러너 필요함을 @파이프 와 연계
- [중간] 8.2.1 · funding-schema 1장: 마이그레이션 도구 미정("예: Alembic"). DDL이 `IF NOT EXISTS` 수동 SQL과
  향후 마이그레이션 도구로 이원화될 위험. ORM 없이 Alembic만 쓰면 SQLAlchemy 의존이 생김.
  대안: Alembic(raw `op.execute` SQL) 또는 순수 SQL 버전 파일 도구 중 1개 확정, 현 DDL을 버전 1로 편입,
  10.2.2 "배포 전 Job"이 그 도구를 실행하도록 명시
- [중간] 5.1.2 F5 · 8.2.2: 행 잠금 트랜잭션 안에서 KMS 호출 시 네트워크 지연만큼 잠금이 길어짐.
  대안: 받을 곳 암 · 복호화는 잠금 밖(트랜잭션 전 · 후)에서 수행, 잠금 구간은 SQL만. 세션에
  `lock_timeout`(예: 2초) · `statement_timeout` 설정을 6.3에 추가
- [중간] 4.3.2 S1 · S2 Retry 1회: 재시도 대상 내부 API가 모두 멱등이어야 함. 대상 API별 멱등 근거(조건부 갱신 ·
  유일 제약)를 API 명세 또는 6.3 필수 시험에 "같은 내부 요청 2회 → 결과 동일" 항목으로 추가
- [중간] 6.1.1 share: Pillow 처리는 CPU 사용 + 메모리 급증. 업로드 크기 상한(예: 10MB) · 픽셀 수 상한
  (`Image.MAX_IMAGE_PIXELS`)과 Pod 메모리 limit을 함께 정해야 압축 폭탄 · OOM 방지
- [낮음] 6.1.1 공통 라이브러리: 팀 표준(가이드 §6.1)의 mypy 또는 pyright, 린터(ruff), import 규칙 점검
  (import-linter 또는 7.1 grep)을 CI 도구로 표에 추가. pytest 플러그인(pytest-cov 등)도 버전 고정
- [낮음] 8.2.1: 연결 수 계산 없음. 서비스 3개 × Pod 2개 × 풀 크기(+ 마이그레이션 · 운영자)가 RDS 인스턴스
  `max_connections` 이내인지 7.2.1 인스턴스 크기와 함께 한 줄로 기재
- [낮음] 6.1.1 버전: Python 3.14 휠 확인 대상에 psycopg[binary] · Pillow 외 cryptography(PyJWT RS 서명 시) 포함

### 질문 사항
- JWT 서명 방식이 HS256(공유 비밀)인지 RS256(공개키)인지? 인가자 · member 간 키 공유 방식에 따라 PyJWT 추가 의존이 달라짐
- 멱등 재전송 시 `ON CONFLICT DO NOTHING` 뒤 기존 신고를 재조회해 첫 응답과 같은 본문을 돌려주는지, 아니면 409인지?
- 주기 작업 HTTP 호출 1회당 처리 건수 상한(LIMIT n)과 CronJob 쪽 시간 제한은 얼마인지?
- 공통 코드 서비스별 복제 시 `test_common_contract.py`를 3개 서비스에 동일 파일로 두고 CI에서 차이 검사하는지?
