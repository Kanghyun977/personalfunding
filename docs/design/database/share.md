# share 서비스 데이터 설계서

## 데이터설계 요약

| 항목 | 내용 |
|-----|-----|
| 대상 서비스 | `share` (사진 올리기 · 공유 기록 · 미리보기 메타 · 마무리 카드 · 사진 정리) |
| DBMS | PostgreSQL (AWS 관리형 DB 1개, 서비스별 스키마 분리) |
| 스키마 | `share` (이 서비스 전용 DB 계정만 접근) |
| 테이블 | 3개: `photo`(사진 메타), `closing_card`(마무리 카드), `activity_log`(측정 기록) |
| 객체 저장소 | 처리된 사진 파일만 `photos/{photo_key}.jpg` (원본 미저장, NFR-23). 테이블은 메타만 보관 |
| 서비스 간 외래 키 | 없음. `funding_id`는 문자열(UUID)로만 보관. 카드 정리는 funding `exists = false` 결과로만 |
| 서비스 내부 외래 키 | 1개: `closing_card.photo_key` → `photo.photo_key` (`ON DELETE SET NULL`) |
| 개인정보 컬럼 | 없음. 금액 · 계좌 · 친구 이름 필드 자체 없음 (NFR-10). 측정 기록은 회원 ID도 제외 (NFR-21) |
| 캐시 | 서버 측 캐시 사용 안 함. 사진은 CDN 캐시 (근거: `cache-db-design.md` 3.2) |
| 근거 문서 | `docs/design/class/share.puml`, `docs/design/api/share-api.yaml`, 내부 시퀀스 `share-*.puml` |

---

## 1. 설계 원칙

- 클래스 설계서 엔티티와 1:1 매핑. 영속 엔티티는 `Photo` · `ClosingCard` · `ActivityLogEntry` 3개  
  (`ProcessedImage` · `FundingPublicSummary` · `PhotoKeyStatus` 등은 호출 중 값이라 테이블 없음)  
- 문구(초대 문구 · 마무리 인사 문구)는 설정값(`ContentSettingsPort`)에서 읽으므로 테이블 없음. 카드에는 `phrase_id`만 저장  
- 미리보기 메타는 응답 시점에 funding 공개 요약(S2)으로 만들고 저장하지 않음  
- 초대 토큰 원문은 저장하지 않고 SHA-256 해시만 저장 (`closing_card_rules.hash_invite_token`)  
- 시각은 모두 `TIMESTAMPTZ`(UTC). 감사용 공통 컬럼은 엔티티에 없으므로 추가하지 않음

---

## 2. 엔티티 → 테이블 매핑

| 엔티티 | 테이블 | 저장소 어댑터 | 비고 |
|-------|-------|------------|-----|
| `Photo` (domain) | `share.photo` | `PostgresPhotoRepository` | 사진 1장 = 1행. 파일은 객체 저장소 |
| `ClosingCard` (domain) | `share.closing_card` | `PostgresClosingCardRepository` | 펀딩 1개당 카드 1장 |
| `ActivityLogEntry` (application.models) | `share.activity_log` | `PostgresActivityLogRepository` | 추가 전용. 논리 아키텍처 4.3 형식 |

---

## 3. 테이블 상세

### 3.1 photo (사진 메타)

| 컬럼 | 타입 | 제약 | 엔티티 필드 | 설명 |
|-----|-----|-----|----------|-----|
| `photo_key` | `VARCHAR(64)` | PK, URL 안전 문자만 | `photo_key` | 무작위 128비트 이상 키 (NFR-12) |
| `storage_path` | `VARCHAR(200)` | NOT NULL, UNIQUE | `storage_path` | `photos/{photo_key}.jpg` |
| `owner_member_id` | `UUID` | NOT NULL | `owner_member_id` | 올린 회원 ID (member 외래 키 없음) |
| `purpose` | `VARCHAR(10)` | NOT NULL, `GIFT` · `PURCHASE` | `purpose` | 선물 사진 / 구매 인증 사진 |
| `width` | `INTEGER` | NOT NULL, 1 ~ 1280 | `width` | 처리 뒤 가로(px) |
| `height` | `INTEGER` | NOT NULL, 1 ~ 1280 | `height` | 처리 뒤 세로(px) |
| `byte_size` | `INTEGER` | NOT NULL, 1 이상 | `byte_size` | 처리 뒤 JPEG 바이트 수 |
| `uploaded_at` | `TIMESTAMPTZ` | NOT NULL | `uploaded_at` | 업로드 시각 (정리 유예 24시간 기준) |
| `funding_id` | `UUID` | NULL 허용 | `funding_id` | 연결된 펀딩 ID. 구매 인증 사진이 카드에 붙을 때만 채움 |
| `linked_at` | `TIMESTAMPTZ` | NULL 허용 | `linked_at` | 연결 시각 |

- 긴 변 1280px 이하는 `ImageProcessorPort` 계약 값. 짧은 변도 1280을 넘을 수 없으므로 두 컬럼 모두 같은 범위  
- `funding_id`와 `linked_at`은 함께 채우거나 함께 비움 (CHECK 제약)  
- GIFT 사진은 이 테이블에서 펀딩 연결을 기록하지 않음. funding이 사진 키를 보관하고, 정리 때 `photo-key-status`로 확인

### 3.2 closing_card (마무리 카드)

| 컬럼 | 타입 | 제약 | 엔티티 필드 | 설명 |
|-----|-----|-----|----------|-----|
| `funding_id` | `UUID` | PK | `funding_id` | 펀딩 1개당 1장. funding 외래 키 없음 |
| `owner_member_id` | `UUID` | NOT NULL | `owner_member_id` | 주인공 회원 ID (member 외래 키 없음) |
| `phrase_id` | `VARCHAR(20)` | NOT NULL | `phrase_id` | 고른 인사 문구 ID (예: `THX-01`) |
| `has_extra_line` | `BOOLEAN` | NOT NULL, 기본 false | `has_extra_line` | "모인 만큼에 맞는 선물로 바꿨어요" 문장 표시 여부 |
| `photo_key` | `VARCHAR(64)` | NULL 허용, FK → `photo` | `photo_key` | 구매 인증 사진 (없으면 NULL) |
| `invite_token_hash` | `CHAR(64)` | NOT NULL, UNIQUE | `invite_token_hash` | 초대 토큰 SHA-256 16진. 친구 카드 조회 키 |
| `saved_at` | `TIMESTAMPTZ` | NOT NULL | `saved_at` | 마지막 저장 시각 (덮어쓰기 시 갱신) |

- 금액 · 계좌 정보 · 친구 이름 컬럼 없음 (NFR-10). 문구 본문도 저장하지 않음(설정값에서 `phrase_id`로 조회)  
- `photo_key` 외래 키는 같은 스키마 안이므로 허용. 사진 행이 먼저 지워져도 카드는 사진 없이 남음(`SET NULL`)

### 3.3 activity_log (측정 기록)

| 컬럼 | 타입 | 제약 | 엔티티 필드 | 설명 |
|-----|-----|-----|----------|-----|
| `log_id` | `BIGINT` | PK, 자동 증가 | - | 저장용 일련번호 (엔티티 밖, 행 식별용) |
| `event_name` | `VARCHAR(50)` | NOT NULL | `event_name` | `share_sent` · `closing_card_saved` |
| `occurred_at` | `TIMESTAMPTZ` | NOT NULL | `occurred_at` | 발생 시각 |
| `funding_id` | `UUID` | NULL 허용 | `funding_id` | 펀딩 ID (funding 외래 키 없음) |
| `step` | `VARCHAR(50)` | NULL 허용 | `step` | 공유: `shareType`, 카드: 사진 있음/없음 |
| `choice` | `VARCHAR(50)` | NULL 허용 | `choice` | 공유: `channel`, 카드: 문구 ID |
| `amount` | `NUMERIC(10,4)` | NULL 허용 | `amount` | share는 항상 NULL. funding 기록과 같은 형식 유지용 |

- 회원 ID · 이름 · 연락처 · 계좌번호 · 링크(초대 토큰 포함) 컬럼 없음 (NFR-21, `ActivityLogPort` 계약)  
- `event_name` 허용 값은 CHECK로 제한하지 않음. funding 기록과 형식을 맞추고, 이벤트 추가 시 DDL 변경을 피하기 위함  
  (값 검증은 서비스 몫) [아키 판단]  
- 컬럼 이름 · 타입은 funding `activity_log`와 같게 맞춤. 운영자 SQL 추출에서 두 스키마를 `UNION ALL`로 합침  
  (서비스 코드의 크로스 스키마 조인은 금지. 운영 분석용 읽기 전용 추출만 해당)

---

## 4. 관계

| 관계 | 종류 | 설명 |
|-----|-----|-----|
| `closing_card.photo_key` → `photo.photo_key` | 외래 키 (서비스 내부) | 0..1 : 0..1. 카드 저장 트랜잭션에서 새 사진 `link_to_funding`, 이전 사진 `unlink` |
| `photo.funding_id` · `closing_card.funding_id` · `activity_log.funding_id` → funding | 논리 참조만 | 서비스 간 외래 키 금지. 존재 여부는 funding 내부 API(S2)로 확인 |
| `photo.owner_member_id` · `closing_card.owner_member_id` → member | 논리 참조만 | Gateway가 넣은 회원 ID 문자열 |

---

## 5. 조회 패턴과 인덱스

| 조회 패턴 (포트 메서드) | SQL 형태 | 사용 인덱스 | 근거 |
|---------------------|---------|----------|-----|
| `PhotoRepository.find_by_key` · `delete` · `link_to_funding` · `unlink` | `WHERE photo_key = $1` | PK | 카드 저장 · 정리 1건 단위 |
| `PhotoRepository.lock_active_batch(after_key, 500)` (주기 작업) | `WHERE photo_key > $1 ORDER BY photo_key LIMIT $2 FOR UPDATE SKIP LOCKED` (키셋 페이지) | PK | 키 순서 계약. 5분 주기 겹침 방지 |
| `ClosingCardRepository.upsert` | `INSERT ... ON CONFLICT (funding_id) DO UPDATE` | PK | 펀딩 1개당 1장, 덮어쓰기 |
| `find_by_invite_token_hash` | `WHERE invite_token_hash = $1` | `uq_closing_card_invite_token_hash` | 친구가 초대 링크로 카드 조회 |
| `list_funding_ids(after_id, 500)` (주기 작업) | `WHERE funding_id > $1 ORDER BY funding_id LIMIT $2` (키셋 페이지) | PK | 정리 대상 확인용 |
| `ClosingCardRepository.delete` | `WHERE funding_id = $1` | PK | 정리 |
| 카드의 사진 참조 해제 (`ON DELETE SET NULL`) | `WHERE photo_key = $1` | `ix_closing_card_photo_key` | 사진 행 삭제 시 외래 키 검사 순차 조회 방지 |
| `ActivityLog.append` | `INSERT` | - | 추가 전용 |
| 운영자 기간별 추출 | `WHERE occurred_at >= $1 AND occurred_at < $2` | `ix_activity_log_occurred_at` | 시범 운영 지표 집계 (NFR-21) |

- 정리 대상 선별(GIFT 미참조 · PURCHASE 미연결 · 24시간 경과)은 `cleanup_rules.select_targets`가 메모리에서 판단.  
  `lock_active_batch`가 키 순서 배치이므로 `uploaded_at` · `purpose` 인덱스는 두지 않음  
  (시범 운영 사진 수 수천 장 이하. 1회 500건). 사진이 수만 장을 넘으면 `(funding_id, uploaded_at)` 부분 인덱스 검토  
- 해결(2026-12-11, 클로니): 500장 초과 시 앞쪽만 반복 검사되던 문제를 키셋 페이지(마지막 키 이후 읽기)로 바꿔 한 회차에 전체를 순회함.  
  (클래스 `lock_active_batch(after_key, limit)` · `list_funding_ids(after_id, limit)`, 시퀀스 share-사진정리 반영)  

---

## 6. 데이터 수명 · 삭제 (사진 정리 주기 작업)

| 데이터 | 생성 | 삭제 조건 | 처리 주체 |
|-------|-----|---------|---------|
| GIFT 사진 메타 + 파일 | 선물 사진 올리기 | funding 확인 결과 `referenced = false`이고 업로드 뒤 24시간 경과 | `PhotoCleanupService` (5분 주기) |
| PURCHASE 사진 메타 + 파일 | 구매 인증 사진 올리기 | `funding_id` 없음(카드 미연결)이고 24시간 경과 | 같음 |
| 마무리 카드 + 카드 사진 | 카드 저장 | funding 확인 결과 그 펀딩이 `exists = false`일 때만 | 같음 |
| 측정 기록 | 공유 · 카드 저장 | 개인정보가 없어 자동 삭제 없음. 보관 기간은 funding 측정 기록과 같은 정책 | 운영 |
| 백업 보관본 | 관리형 DB 자동 백업 | 7일 보관 후 자동 소멸 | AWS |

- 카드 정리 규칙: `result.fundings`에 없는 펀딩 ID의 카드, 확인 결과에 없는 사진 키는 지우지 않음 (모를 땐 남김)  
- funding 확인 실패(`FundingUnavailableError`)면 아무것도 지우지 않음 (`skipped = true`)  
- 삭제 순서: 객체 저장소 파일 삭제 성공 → 메타 행 삭제. 파일 삭제 실패면 메타를 남겨 다음 주기에 재시도  
- 지운 사진 경로는 CDN 무효화 1회 요청 (실패해도 CDN 캐시 최대 1일 뒤 소멸)

---

## 7. 접근 · 보안

- DB 계정: `share` 서비스 전용 계정은 `share` 스키마에만 권한. funding 스키마 조회 · 조인 금지  
- 측정 기록 추출용 읽기 전용 계정(운영자)은 `share.activity_log` SELECT만 허용  
- 사진 키는 추측 불가 값이지만 로그에는 경고 시 사진 키만 남김. 초대 토큰 원문은 로그 · DB 모두 금지

---

## 8. 결정 기록

| 결정 | 선택 | 대안 | 이유 |
|-----|-----|-----|-----|
| 카드의 펀딩 참조 | 외래 키 없음, 정리는 `exists = false`로만 | funding 스키마 외래 키 | 서비스별 스키마 소유. 크로스 스키마 외래 키는 배포 · 삭제 순서를 묶음 |
| 카드 → 사진 | 서비스 내부 외래 키 `SET NULL` | 외래 키 없음 | 같은 스키마 안이라 무결성 보장 비용 작음. 사진이 먼저 지워져도 카드 유지 |
| 초대 토큰 보관 | SHA-256 해시만 | 원문 | DB 유출 시 받을 곳 화면 접근 차단 (NFR-12) |
| 측정 기록 위치 | `share` 스키마 자체 보관 | funding에 전송 | 쓰기가 한 서비스 안에서 끝남(논리 아키텍처 5.2). 형식만 통일 |
| 정리용 인덱스 | PK 순서 배치만 | `uploaded_at` 인덱스 | 시범 운영 규모에서 이득 없음 (YAGNI) |

- DDL: `share-schema.md`, ERD: `share-erd.puml`
