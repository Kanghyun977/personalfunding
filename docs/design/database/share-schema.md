# share 서비스 DB 스키마 스크립트

## 개요

| 항목 | 내용 |
|-----|-----|
| DBMS | PostgreSQL 15 이상 (AWS 관리형 DB) |
| 스키마 | `share` |
| 테이블 | `share.photo`, `share.closing_card`, `share.activity_log` |
| 실행 순서 | 1. 스키마 → 2. `photo` → 3. `closing_card`(사진 외래 키) → 4. `activity_log` → 5. 인덱스 → 6. 주석 → 7. 권한 |
| 실행 주체 | 배포 파이프라인의 마이그레이션 단계 (DB 관리자 계정) |
| 근거 | `share.md`, `docs/design/class/share.puml` |

- 스크립트는 여러 번 실행해도 오류가 나지 않도록 `IF NOT EXISTS` 사용  
- 서비스 간 외래 키 없음. `funding_id` · `owner_member_id`는 값만 보관

---

## 1. 스키마 · 테이블 · 인덱스

```sql
-- =========================================================
-- share 서비스 스키마 (wishmoa v0.1)
-- =========================================================
CREATE SCHEMA IF NOT EXISTS share;

-- ---------------------------------------------------------
-- 사진 메타 (Photo). 파일은 객체 저장소 photos/{photo_key}.jpg
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS share.photo (
    photo_key        VARCHAR(64)  NOT NULL,
    storage_path     VARCHAR(200) NOT NULL,
    owner_member_id  UUID         NOT NULL,
    purpose          VARCHAR(10)  NOT NULL,
    width            INTEGER      NOT NULL,
    height           INTEGER      NOT NULL,
    byte_size        INTEGER      NOT NULL,
    uploaded_at      TIMESTAMPTZ  NOT NULL,
    funding_id       UUID         NULL,
    linked_at        TIMESTAMPTZ  NULL,
    CONSTRAINT pk_photo PRIMARY KEY (photo_key),
    CONSTRAINT uq_photo_storage_path UNIQUE (storage_path),
    CONSTRAINT ck_photo_key_format CHECK (photo_key ~ '^[A-Za-z0-9_-]{22,64}$'),
    CONSTRAINT ck_photo_purpose CHECK (purpose IN ('GIFT', 'PURCHASE')),
    CONSTRAINT ck_photo_width CHECK (width BETWEEN 1 AND 1280),
    CONSTRAINT ck_photo_height CHECK (height BETWEEN 1 AND 1280),
    CONSTRAINT ck_photo_byte_size CHECK (byte_size > 0),
    CONSTRAINT ck_photo_link_pair CHECK ((funding_id IS NULL) = (linked_at IS NULL))
);

-- ---------------------------------------------------------
-- 마무리 카드 (ClosingCard). 펀딩 1개당 1장, funding 외래 키 없음
-- 금액 · 계좌 · 친구 이름 컬럼 없음 (NFR-10)
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS share.closing_card (
    funding_id         UUID        NOT NULL,
    owner_member_id    UUID        NOT NULL,
    phrase_id          VARCHAR(20) NOT NULL,
    has_extra_line     BOOLEAN     NOT NULL DEFAULT FALSE,
    photo_key          VARCHAR(64) NULL,
    invite_token_hash  CHAR(64)    NOT NULL,
    saved_at           TIMESTAMPTZ NOT NULL,
    CONSTRAINT pk_closing_card PRIMARY KEY (funding_id),
    CONSTRAINT uq_closing_card_invite_token_hash UNIQUE (invite_token_hash),
    CONSTRAINT ck_closing_card_token_hash_hex CHECK (invite_token_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT fk_closing_card_photo FOREIGN KEY (photo_key)
        REFERENCES share.photo (photo_key) ON DELETE SET NULL
);

-- 사진 행 삭제 시 외래 키 검사용
CREATE INDEX IF NOT EXISTS ix_closing_card_photo_key
    ON share.closing_card (photo_key)
    WHERE photo_key IS NOT NULL;

-- ---------------------------------------------------------
-- 측정 기록 (ActivityLogEntry). 추가 전용, 개인정보 없음 (NFR-21)
-- funding.activity_log와 같은 컬럼 형식
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS share.activity_log (
    log_id       BIGINT GENERATED ALWAYS AS IDENTITY,
    event_name   VARCHAR(50)   NOT NULL,
    occurred_at  TIMESTAMPTZ   NOT NULL,
    funding_id   UUID          NULL,
    step         VARCHAR(50)   NULL,
    choice       VARCHAR(50)   NULL,
    amount       NUMERIC(10,4) NULL,
    CONSTRAINT pk_activity_log PRIMARY KEY (log_id)
);

-- 운영자 기간별 추출
CREATE INDEX IF NOT EXISTS ix_activity_log_occurred_at
    ON share.activity_log (occurred_at);
```

---

## 2. 주석

```sql
COMMENT ON SCHEMA share IS 'share 서비스 전용 스키마 (사진, 마무리 카드, 측정 기록)';

COMMENT ON TABLE  share.photo IS '처리된 사진 메타. 파일은 객체 저장소, 원본 미저장';
COMMENT ON COLUMN share.photo.photo_key IS '추측 불가 사진 키 (128비트 이상, URL 안전)';
COMMENT ON COLUMN share.photo.storage_path IS '객체 저장소 경로 photos/{photo_key}.jpg';
COMMENT ON COLUMN share.photo.owner_member_id IS '올린 회원 ID (member 외래 키 없음)';
COMMENT ON COLUMN share.photo.purpose IS 'GIFT=선물 사진, PURCHASE=구매 인증 사진';
COMMENT ON COLUMN share.photo.uploaded_at IS '업로드 시각 (정리 유예 24시간 기준)';
COMMENT ON COLUMN share.photo.funding_id IS '카드에 연결된 펀딩 ID (PURCHASE만, funding 외래 키 없음)';
COMMENT ON COLUMN share.photo.linked_at IS '카드 연결 시각';

COMMENT ON TABLE  share.closing_card IS '마무리 카드. 펀딩 1개당 1장. exists=false 확인 시에만 정리';
COMMENT ON COLUMN share.closing_card.funding_id IS '펀딩 ID (funding 외래 키 없음)';
COMMENT ON COLUMN share.closing_card.phrase_id IS '인사 문구 ID (문구 본문은 설정값)';
COMMENT ON COLUMN share.closing_card.has_extra_line IS '선물 바꿈 안내 문장 표시 여부';
COMMENT ON COLUMN share.closing_card.photo_key IS '구매 인증 사진 키';
COMMENT ON COLUMN share.closing_card.invite_token_hash IS '초대 토큰 SHA-256 16진 (원문 미저장)';

COMMENT ON TABLE  share.activity_log IS '측정 기록 (회원 ID, 이름, 연락처, 계좌번호, 링크 제외)';
COMMENT ON COLUMN share.activity_log.event_name IS 'share_sent | closing_card_saved';
COMMENT ON COLUMN share.activity_log.step IS '공유: shareType, 카드: 사진 있음/없음';
COMMENT ON COLUMN share.activity_log.choice IS '공유: channel, 카드: 문구 ID';
COMMENT ON COLUMN share.activity_log.amount IS 'share는 항상 NULL (funding 형식 통일용)';
```

---

## 3. 권한 (운영 계정 생성 후 실행)

```sql
-- share_app: 서비스 실행 계정, ops_readonly: 운영자 측정 기록 추출 계정
-- 계정은 인프라 코드가 비밀값 저장소의 비밀번호로 미리 만듦. 없으면 건너뜀
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'share_app') THEN
        GRANT USAGE ON SCHEMA share TO share_app;
        GRANT SELECT, INSERT, UPDATE, DELETE
            ON share.photo, share.closing_card TO share_app;
        GRANT INSERT ON share.activity_log TO share_app;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ops_readonly') THEN
        GRANT USAGE ON SCHEMA share TO ops_readonly;
        GRANT SELECT ON share.activity_log TO ops_readonly;
    END IF;
    REVOKE ALL ON SCHEMA share FROM PUBLIC;
END
$$;
```

- `share_app`은 `activity_log`에 INSERT만 가능 (추가 전용 계약을 DB 권한으로도 보장)

---

## 4. 저장소 어댑터 주요 SQL (참고)

```sql
-- ClosingCardRepository.upsert: 이전 사진 키 반환 (없으면 NULL)
WITH prev AS (
    SELECT photo_key FROM share.closing_card WHERE funding_id = $1 FOR UPDATE
)
INSERT INTO share.closing_card
    (funding_id, owner_member_id, phrase_id, has_extra_line, photo_key, invite_token_hash, saved_at)
VALUES ($1, $2, $3, $4, $5, $6, $7)
ON CONFLICT (funding_id) DO UPDATE
   SET phrase_id = EXCLUDED.phrase_id,
       has_extra_line = EXCLUDED.has_extra_line,
       photo_key = EXCLUDED.photo_key,
       invite_token_hash = EXCLUDED.invite_token_hash,
       saved_at = EXCLUDED.saved_at
RETURNING (SELECT photo_key FROM prev) AS previous_photo_key;

-- PhotoRepository.lock_active_batch(after_key, limit): 키셋 페이지, 겹친 주기 중복 방지
SELECT photo_key, storage_path, owner_member_id, purpose, width, height,
       byte_size, uploaded_at, funding_id, linked_at
  FROM share.photo
 WHERE ($1::text IS NULL OR photo_key > $1)
 ORDER BY photo_key
 LIMIT $2
 FOR UPDATE SKIP LOCKED;

-- PhotoRepository.link_to_funding / unlink
UPDATE share.photo SET funding_id = $2, linked_at = $3 WHERE photo_key = $1;
UPDATE share.photo SET funding_id = NULL, linked_at = NULL WHERE photo_key = $1;
```

---

## 5. 롤백

```sql
-- 개발 · 시험 환경 전용. 운영에서는 실행 금지
DROP SCHEMA IF EXISTS share CASCADE;
```

- 실행 검증: 이 PC에 PostgreSQL 실행 환경이 없어 DDL 실행 검사는 하지 않음.  
  개발 단계 마이그레이션 첫 실행에서 확인 필요
