## 재리뷰 의견 (데브-백)
> 대상: HL 6.1.1.1 · 6.3.1 · ADR-019, 반영표 2.1, `class/share.puml`, `external-integrations.md` (2026-12-11)

### 최종 판정: 승인
- 높음 2건 모두 해소. 아래 [낮음] 2건은 다음 단계(상세 설계 · 개발 착수) 중 정리해도 됨

### 높음 2건 재판정
| # | 항목 | 판정 | 근거 |
|---|-----|-----|-----|
| B1 | 실행 방식 미정 | 해소 | 6.1.1.1에 3개 서비스 공통 동기 `def` + psycopg_pool(최대 5, 대기 2초) · ORM 없음 · httpx 동기 · 스레드 풀 40 고정. 비동기 대안 기각 이유까지 ADR-019에 남음 |
| B2 | 통합 시험 계층 없음 | 해소 | 6.3.1 통합(DB) 계층에 testcontainers(RDS 같은 주 버전) · 마이그레이션 0001 실행 · 모든 PR 실행 명시. 스레드 50개 동시 커밋 검증식(합계 = Σ신고, 행 수 = 성공 수)과 12.4.2 기대값 표 연결 |

### 남은 사항 (승인 조건 아님)
- [낮음] 6.3.1 "12.4.2 표 7가지"와 반영표 G3 "9가지 경우" 숫자 불일치. 12.4.2 실제 행 수로 한쪽 통일
- [낮음] ADR-019 상태 "제안" → 이번 재리뷰 통과로 "승인" 변경 권고

### 설정 출처 판단: SSM Parameter Store로 통일 (로컬 · CI는 파일 구현체)
- 근거: funding은 이미 `ConfigStorePolicyConfig`(Parameter Store)로 설계됨. share만 파일이면 같은 문제(재배포 없이 문구 변경,
  변경 이력)를 두 방식으로 풀게 됨. 포트(`ContentSettingsPort`)는 그대로라 어댑터만 바꾸면 되고 시험 영향 없음
- 바꿀 곳
  1. `docs/design/class/share.puml` 460행 `ConfigContentSettings` → `ParameterStoreContentSettings(client_factory, parameter_prefix,
     photo_cdn_base_url, cache_seconds, clock)`로 변경(funding 어댑터와 같은 모양). 로컬 · CI용 `FileContentSettings(config_path)` 추가
  2. `docs/design/external-integrations.md` 86행 환경변수 `CONTENT_CONFIG_PATH` → `CONTENT_PARAMETER_PREFIX`(funding과 이름 규칙 통일),
     151행 share 읽기 실패 처리 "500" → "마지막 캐시 값 사용, 캐시도 없으면 503"(funding과 같은 규칙), 160 ~ 161행 "검토 필요" 삭제
  3. HL 문서는 이미 Parameter Store 기준이라 수정 없음
