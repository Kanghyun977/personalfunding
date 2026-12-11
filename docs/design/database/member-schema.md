# member 서비스 DB 스키마 스크립트

## 개요

| 항목 | 내용 |
|-----|-----|
| DBMS | PostgreSQL 15 이상 (AWS 관리형 DB, `gen_random_uuid()` 기본 제공 버전) |
| 스키마 | `member` |
| 테이블 | `member.member`, `member.pending_deletion` |
| 실행 순서 | 1. 스키마 → 2. 테이블 → 3. 인덱스 → 4. 주석 → 5. 권한(운영 계정 생성 후) |
| 실행 주체 | 배포 파이프라인의 마이그레이션 단계 (DB 관리자 계정). 서비스 실행 계정은 DDL 권한 없음 |
| 근거 | `member.md`, `docs/design/class/member.puml` |

- 스크립트는 여러 번 실행해도 오류가 나지 않도록 `IF NOT EXISTS` 사용  
- 회원 ID는 애플리케이션(`member_rules.new_member`)이 만들며, DB 기본값 `gen_random_uuid()`는 수동 입력 대비용

---

## 1. 스키마 · 테이블 · 인덱스

```sql
-- =========================================================
-- member 서비스 스키마 (wishmoa v0.1)
-- =========================================================
CREATE SCHEMA IF NOT EXISTS member;

-- ---------------------------------------------------------
-- 회원 (Member)
-- 개인정보: kakao_member_no, nickname -> 탈퇴 시 즉시 삭제
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS member.member (
    member_id        UUID         NOT NULL DEFAULT gen_random_uuid(),
    kakao_member_no  VARCHAR(32)  NOT NULL,
    nickname         VARCHAR(100) NOT NULL,
    joined_at        TIMESTAMPTZ  NOT NULL,
    last_login_at    TIMESTAMPTZ  NOT NULL,
    CONSTRAINT pk_member PRIMARY KEY (member_id),
    CONSTRAINT uq_member_kakao_member_no UNIQUE (kakao_member_no),
    CONSTRAINT ck_member_nickname_not_blank CHECK (length(btrim(nickname)) > 0),
    CONSTRAINT ck_member_login_after_join CHECK (last_login_at >= joined_at)
);

-- ---------------------------------------------------------
-- 탈퇴 삭제 대기 (PendingDeletion)
-- 회원 ID만 보관. member 행은 이미 삭제되므로 외래 키 없음
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS member.pending_deletion (
    member_id       UUID        NOT NULL,
    requested_at    TIMESTAMPTZ NOT NULL,
    attempt_count   INTEGER     NOT NULL DEFAULT 0,
    last_failed_at  TIMESTAMPTZ NULL,
    CONSTRAINT pk_pending_deletion PRIMARY KEY (member_id),
    CONSTRAINT ck_pending_deletion_attempt_count CHECK (attempt_count >= 0)
);

-- 주기 작업 lock_oldest: ORDER BY requested_at LIMIT n FOR UPDATE SKIP LOCKED
CREATE INDEX IF NOT EXISTS ix_pending_deletion_requested_at
    ON member.pending_deletion (requested_at, member_id);
```

---

## 2. 주석

```sql
COMMENT ON SCHEMA member IS 'member 서비스 전용 스키마 (카카오 로그인, 탈퇴)';

COMMENT ON TABLE  member.member IS '회원. 탈퇴 시 즉시 물리 삭제';
COMMENT ON COLUMN member.member.member_id IS '회원 ID (UUID, JWT sub)';
COMMENT ON COLUMN member.member.kakao_member_no IS '카카오 회원 번호 (개인정보, 로그 금지)';
COMMENT ON COLUMN member.member.nickname IS '카카오 닉네임 (개인정보, 친구 화면 주인공 이름)';
COMMENT ON COLUMN member.member.joined_at IS '가입 시각 (UTC)';
COMMENT ON COLUMN member.member.last_login_at IS '마지막 로그인 시각 (UTC)';

COMMENT ON TABLE  member.pending_deletion IS '탈퇴 회원의 funding 데이터 삭제 대기 (개인정보 없음)';
COMMENT ON COLUMN member.pending_deletion.member_id IS '탈퇴한 회원 ID';
COMMENT ON COLUMN member.pending_deletion.requested_at IS '삭제 요청 시각 (UTC)';
COMMENT ON COLUMN member.pending_deletion.attempt_count IS 'funding 삭제 실패 횟수. 12 이상이면 지연 알림';
COMMENT ON COLUMN member.pending_deletion.last_failed_at IS '마지막 실패 시각 (UTC)';
```

---

## 3. 권한 (운영 계정 생성 후 실행)

```sql
-- 서비스 실행 계정(member_app)은 인프라 코드가 비밀값 저장소의 비밀번호로 미리 만듦
-- 계정이 없으면 이 블록은 건너뜀
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'member_app') THEN
        GRANT USAGE ON SCHEMA member TO member_app;
        GRANT SELECT, INSERT, UPDATE, DELETE
            ON member.member, member.pending_deletion TO member_app;
        REVOKE ALL ON SCHEMA member FROM PUBLIC;
    END IF;
END
$$;
```

---

## 4. 저장소 어댑터 주요 SQL (참고)

```sql
-- add: 동시 첫 로그인 멱등 (충돌 시 0행 -> 재조회)
INSERT INTO member.member (member_id, kakao_member_no, nickname, joined_at, last_login_at)
VALUES ($1, $2, $3, $4, $5)
ON CONFLICT (kakao_member_no) DO NOTHING;

-- lock_oldest(limit): 겹친 주기 중복 처리 방지
SELECT member_id, requested_at, attempt_count, last_failed_at
  FROM member.pending_deletion
 ORDER BY requested_at, member_id
 LIMIT $1
 FOR UPDATE SKIP LOCKED;

-- record_failure: 새 시도 횟수 반환
UPDATE member.pending_deletion
   SET attempt_count = attempt_count + 1,
       last_failed_at = $2
 WHERE member_id = $1
RETURNING attempt_count;
```

---

## 5. 롤백

```sql
-- 개발 · 시험 환경 전용. 운영에서는 실행 금지
DROP SCHEMA IF EXISTS member CASCADE;
```

- 실행 검증: 이 PC에 PostgreSQL 실행 환경이 없어 DDL 실행 검사는 하지 않음.  
  개발 단계 마이그레이션 첫 실행에서 확인 필요
