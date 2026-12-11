# member 서비스 데이터 설계서

## 데이터설계 요약

| 항목 | 내용 |
|-----|-----|
| 대상 서비스 | `member` (카카오 로그인 · 자체 토큰 발급 · 회원 탈퇴 · 탈퇴 삭제 재요청) |
| DBMS | PostgreSQL (AWS 관리형 DB 1개, 서비스별 스키마 분리. 논리 아키텍처 3장 Compute Resource Consolidation) |
| 스키마 | `member` (이 서비스 전용 DB 계정만 접근) |
| 테이블 | 2개: `member`(회원), `pending_deletion`(탈퇴 회원의 funding 데이터 삭제 대기) |
| 서비스 간 외래 키 | 없음. `funding`은 회원 ID 문자열만 보관 |
| 개인정보 컬럼 | `member.kakao_member_no`, `member.nickname`. 탈퇴 시 회원 행 즉시 삭제 |
| 캐시 | 사용 안 함 (근거: `cache-db-design.md` 3.2) |
| 측정 기록 | 없음 (클래스 설계서에 `ActivityLogPort` 없음. 측정 기록은 `funding` · `share` 소유) |
| 근거 문서 | `docs/design/class/member.puml`, `docs/design/api/member-api.yaml`, 내부 시퀀스 `member-*.puml` |

---

## 1. 설계 원칙

- 클래스 설계서 엔티티와 1:1 매핑. 영속 엔티티는 `Member` · `PendingDeletion` 2개뿐임  
  (`KakaoUserProfile` · `ActiveFundingSummary` · `IssuedToken`은 호출 중 메모리 값이라 테이블 없음)  
- 토큰 저장 테이블 없음: 자체 토큰(JWT, JSON Web Token)은 서버 쪽 목록을 두지 않고 갱신 토큰도 없음  
  (`TokenIssuerPort` 계약). 카카오 토큰도 호출 안에서만 쓰고 저장하지 않음  
- 감사용 공통 컬럼(`created_by` 등)은 엔티티에 없으므로 추가하지 않음 (불필요한 추가 설계 금지)  
- 시각은 모두 `TIMESTAMPTZ`(UTC 저장, `ClockPort` 기준)

---

## 2. 엔티티 → 테이블 매핑

| 엔티티 (`member.app.domain`) | 테이블 | 저장소 어댑터 | 비고 |
|----------------------------|-------|------------|-----|
| `Member` | `member.member` | `PostgresMemberRepository` | 회원 1명 = 1행 |
| `PendingDeletion` | `member.pending_deletion` | `PostgresPendingDeletionRepository` | 회원 ID만 보관, 개인정보 없음 |

---

## 3. 테이블 상세

### 3.1 member (회원)

| 컬럼 | 타입 | 제약 | 엔티티 필드 | 설명 |
|-----|-----|-----|----------|-----|
| `member_id` | `UUID` | PK | `member_id` | 무작위 UUID (`member_rules.new_member`) |
| `kakao_member_no` | `VARCHAR(32)` | NOT NULL, UNIQUE | `kakao_member_no` | 카카오 회원 번호(숫자 문자열). 첫 로그인 동시 요청 중복 방지 |
| `nickname` | `VARCHAR(100)` | NOT NULL, 공백만 불가 | `nickname` | 카카오 닉네임. 친구 화면의 주인공 이름 |
| `joined_at` | `TIMESTAMPTZ` | NOT NULL | `joined_at` | 가입 시각 |
| `last_login_at` | `TIMESTAMPTZ` | NOT NULL | `last_login_at` | 마지막 로그인 시각 (`update_login`) |

- `kakao_member_no`는 API · 클래스에서 `str`이므로 문자열로 저장. 카카오 회원 번호는 64비트 정수 범위라 32자로 충분  
- `nickname` 길이 100은 카카오 닉네임 길이 상한 대비 여유값 [아키 판단]. 응답 표시 길이 제한은 화면 몫

### 3.2 pending_deletion (탈퇴 삭제 대기)

| 컬럼 | 타입 | 제약 | 엔티티 필드 | 설명 |
|-----|-----|-----|----------|-----|
| `member_id` | `UUID` | PK | `member_id` | 탈퇴한 회원 ID. `member` 행은 이미 지워졌으므로 외래 키 없음 |
| `requested_at` | `TIMESTAMPTZ` | NOT NULL | `requested_at` | 탈퇴(삭제 요청) 시각 |
| `attempt_count` | `INTEGER` | NOT NULL, 기본 0, 0 이상 | `attempt_count` | funding 삭제 실패 횟수 (`record_failure`가 +1) |
| `last_failed_at` | `TIMESTAMPTZ` | NULL 허용 | `last_failed_at` | 마지막 실패 시각 |

- 시도 횟수 상한으로 포기하지 않음. `attempt_count ≥ 12`(약 1시간)이면 "탈퇴 삭제 지연" 운영 알림  
  (`member_rules.needs_delay_alert`, 기준값은 설정)  
- 같은 회원의 중복 대기 행 방지를 PK로 보장 (탈퇴 재요청이 와도 회원 행이 없으면 아무것도 하지 않음, 204 멱등)

---

## 4. 관계

| 관계 | 종류 | 설명 |
|-----|-----|-----|
| `member` ↔ `pending_deletion` | 논리 관계만 (외래 키 없음) | 탈퇴 트랜잭션에서 `member` 행 삭제와 `pending_deletion` 행 추가가 함께 일어남. 이후 두 행은 동시에 존재하지 않음 |
| `member` ↔ `funding` 스키마 | 서비스 간 참조 없음 | `funding`은 `owner_member_id` 문자열만 보관. 삭제는 S1-b 내부 API(`member-deletions`)로 요청 |

---

## 5. 조회 패턴과 인덱스

| 조회 패턴 (포트 메서드) | SQL 형태 | 사용 인덱스 | 근거 |
|---------------------|---------|----------|-----|
| `find_by_kakao_member_no` | `WHERE kakao_member_no = $1` | `uq_member_kakao_member_no` (유일) | 로그인마다 1회. 유일 제약이 인덱스 겸함 |
| `find_by_id` · `delete` · `update_login` | `WHERE member_id = $1` | PK | 탈퇴 · 로그인 갱신 |
| `add` 충돌 처리 | `INSERT ... ON CONFLICT (kakao_member_no) DO NOTHING` 뒤 재조회 | `uq_member_kakao_member_no` | 동시 첫 로그인 멱등 |
| `lock_oldest(limit)` (주기 작업) | `ORDER BY requested_at, member_id LIMIT $1 FOR UPDATE SKIP LOCKED` | `ix_pending_deletion_requested_at` | 5분 주기 겹침 시 중복 처리 방지 |
| `remove` · `record_failure` | `WHERE member_id = $1` | PK | 1건 단위 처리 |
| `count` | `SELECT count(*)` | 순차 조회 | 대기 행은 평소 0건에 가까움. 인덱스 불필요 |

- 시범 운영 규모(주인공 20 ~ 30명, 첫해 약 1,270건)에서는 `member` 행 수가 수천 건 이하. 추가 인덱스 없음

---

## 6. 데이터 수명 · 삭제

| 데이터 | 생성 | 삭제 | 근거 |
|-------|-----|-----|-----|
| `member` 행 | 첫 카카오 로그인 | 회원 탈퇴 즉시 (트랜잭션 안) | NFR-SYS-070, NFR-08 |
| `pending_deletion` 행 | 회원 탈퇴 트랜잭션 | funding 삭제 성공 시 (`remove`) | `member-회원탈퇴`, `member-탈퇴삭제재요청` |
| 백업 보관본 | 관리형 DB 자동 백업 | 7일 보관 후 자동 소멸 | 논리 아키텍처 5.2 "보관본까지 7일 이내 완전 삭제" |

- 탈퇴 흐름: `begin` → `member` 삭제 + `pending_deletion` 추가 → `commit` → funding 삭제 요청  
  → 성공이면 대기 행 삭제, 실패면 `record_failure`. 주기 작업(5분)이 `lock_oldest(100)`로 다시 요청  
- 카카오 회원 번호는 회원 행 삭제 전 메모리에만 보관했다가 카카오 연결 끊기에 씀 (DB에 남기지 않음)

---

## 7. 접근 · 보안

- DB 계정: `member` 서비스 전용 계정은 `member` 스키마에만 권한. 다른 서비스 스키마 조회 · 조인 금지  
- 접속 정보는 AWS 비밀값 저장소 → 환경변수(`DATABASE_URL` 등 이름만 기재). 설계서에 값 기재 안 함  
- 로그: 카카오 회원 번호 · 닉네임 · 토큰 값을 남기지 않음. 지연 알림 로그는 회원 ID만 (NFR-11)

---

## 8. 결정 기록

| 결정 | 선택 | 대안 | 이유 |
|-----|-----|-----|-----|
| 탈퇴 회원 행 처리 | 즉시 물리 삭제 | 소프트 삭제(`deleted_at`) | 개인정보(닉네임 · 카카오 회원 번호)를 남기지 않음. 대기 목록은 회원 ID만으로 충분 |
| 삭제 대기 외래 키 | 없음 | `member` 참조 | 대기 행이 생기는 순간 회원 행이 사라지므로 참조 대상 없음 |
| 토큰 저장 | 없음 | 토큰 차단 목록 테이블 | 갱신 토큰 · 로그아웃 기능 없음(v0.1). 필요 시 확장 단계에서 캐시 차단 목록 검토 |

- DDL: `member-schema.md`, ERD: `member-erd.puml`
