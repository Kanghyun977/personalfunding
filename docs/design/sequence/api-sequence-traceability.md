# API-시퀀스 추적표 (검증 프로토콜 5번: API-시퀀스 일치)

- 작성: 아키 (2026-12-11)  
- 기준(정답): `docs/design/api/member-api.yaml`, `funding-api.yaml`, `share-api.yaml` (swagger-cli 통과본)  
- 대상: `docs/design/sequence/outer/*.puml` 10개, `docs/design/sequence/inner/*.puml` 26개  
- 원칙: API를 고치지 않고 시퀀스를 API에 맞춤. API 쪽 보완이 필요한 점은 7장 예외로만 기록  
- 반영한 API 변경: funding 오류 코드 통일(`VALIDATION_ERROR` → `VALIDATION_FAILED`, `RATE_LIMITED` → `TOO_MANY_REQUESTS`)

## 1. 결과 요약

| 항목 | 수정 전 | 수정 후 |
|------|--------:|--------:|
| 시퀀스에만 있는 호출 (메서드+경로) | 6 | 0 |
| API에만 있고 어떤 시퀀스에도 없는 호출 | 1 | 0 |
| API에 없는 오류 코드 · 상태-코드 짝 불일치 (`NNN {code: X}`, `오류(X)`) | 5 | 0 |
| API에서 바뀐 옛 이름 사용 (경로 · 필드 · 이벤트 값) | 17 | 0 |
| 자동 대조 합계 | 29 | 0 |
| 수동 검토로 찾은 불일치 (3장) | 22 | 0 |

- API 작업(메서드+경로) 42개 모두 시퀀스 1개 이상과 연결됨 (2장)  
- 수정 파일 35개 (외부 10, 내부 25). `inner/share-마무리카드조회.puml`은 이미 API와 같아 바꾸지 않음  
- 남은 예외 7건은 시퀀스 불일치가 아니라 API 쪽 보완 후보 · 설계 판단 기록임 (7장)  
- PlantUML 문법 검사 결과는 6장

## 2. API → 시퀀스 추적 매트릭스 (수정 후)

`i/` = inner, `o/` = outer

| 서비스 | 메서드 | 경로 | 시퀀스 |
|--------|--------|------|--------|
| funding | POST | `/api/v1/fundings` | i/funding-선물정보저장, o/02 |
| funding | GET | `/api/v1/fundings/{fundingId}` | i/funding-주인공화면조회, i/funding-펀딩열기, o/01, o/03, o/06, o/08 |
| funding | PATCH | `/api/v1/fundings/{fundingId}/gift` | i/funding-선물정보저장, o/02 |
| funding | GET | `/api/v1/fundings/{fundingId}/burden-estimate` | i/funding-선물정보저장, o/02 |
| funding | PATCH | `/api/v1/fundings/{fundingId}/target` | i/funding-선물정보저장, o/02 |
| funding | PUT | `/api/v1/fundings/{fundingId}/receiver` | i/funding-받을곳저장, o/03 |
| funding | PATCH | `/api/v1/fundings/{fundingId}/rules` | i/funding-처리기준마감저장, o/03 |
| funding | PATCH | `/api/v1/fundings/{fundingId}/deadline` | i/funding-처리기준마감저장, o/03 |
| funding | POST | `/api/v1/fundings/{fundingId}/open` | i/funding-펀딩열기, o/03 |
| funding | PUT | `/api/v1/fundings/{fundingId}/owner-contribution` | i/funding-주인공몫채우기, o/03 |
| funding | GET | `/api/v1/fundings/{fundingId}/reports` | i/funding-정정, o/07 |
| funding | POST | `/api/v1/fundings/{fundingId}/reports/{reportId}/corrections` | i/funding-정정, o/07 |
| funding | POST | `/api/v1/fundings/{fundingId}/manual-deposits` | i/funding-정정, o/07 |
| funding | POST | `/api/v1/fundings/{fundingId}/receipt-confirmation` | i/funding-다받았어요, o/08 |
| funding | GET | `/api/v1/invitations/{inviteToken}` | i/funding-친구용요약조회, o/05, o/06, o/09 |
| funding | POST | `/api/v1/invitations/{inviteToken}/amount-check` | i/funding-친구용요약조회, o/05 |
| funding | GET | `/api/v1/invitations/{inviteToken}/receiver` | i/funding-받을곳조회, o/05 |
| funding | POST | `/api/v1/invitations/{inviteToken}/reports` | i/funding-보냈어요신고, o/05, o/06 |
| funding | GET | `/api/v1/invitations/{inviteToken}/reports/{reportId}` | i/funding-신고수정, o/05 |
| funding | PATCH | `/api/v1/invitations/{inviteToken}/reports/{reportId}` | i/funding-신고수정, o/05 |
| funding | POST | `/api/v1/invitations/{inviteToken}/events` | i/funding-친구용요약조회, o/05 |
| funding | GET | `/internal/v1/fundings/active` | i/funding-주인공화면조회, i/member-카카오로그인, o/01 |
| funding | GET | `/internal/v1/fundings/invitations/{inviteToken}/public-summary` | i/funding-공개요약조회, i/share-초대미리보기응답, o/04 |
| funding | GET | `/internal/v1/fundings/{fundingId}/public-summary` | i/funding-공개요약조회, i/share-마무리카드저장, o/09 |
| funding | POST | `/internal/v1/fundings/photo-key-status` | i/funding-공개요약조회, i/funding-보관기한정리, i/share-사진정리, o/10 |
| funding | POST | `/internal/v1/fundings/member-deletions` | i/funding-탈퇴삭제, i/member-탈퇴삭제재요청, i/member-회원탈퇴, o/10 |
| funding | POST | `/internal/v1/fundings/{fundingId}/pause` | i/funding-펀딩멈춤, o/05 |
| funding | POST | `/internal/v1/fundings/{fundingId}/resume` | i/funding-펀딩멈춤 |
| funding | POST | `/internal/v1/fundings/jobs/close-expired` | i/funding-마감일괄종료, o/06 |
| funding | POST | `/internal/v1/fundings/jobs/purge-receivers` | i/funding-보관기한정리, o/08 |
| funding | POST | `/internal/v1/fundings/jobs/purge-expired` | i/funding-보관기한정리, o/10 |
| member | POST | `/api/v1/members/auth/kakao` | i/member-카카오로그인, o/01 |
| member | DELETE | `/api/v1/members/me` | i/member-회원탈퇴, o/10 |
| member | POST | `/internal/v1/members/jobs/deletion-retry` | i/member-탈퇴삭제재요청, o/10 |
| share | GET | `/api/v1/share/invite-messages` | o/04 |
| share | GET | `/api/v1/share/closing-card-phrases` | i/share-마무리카드저장(설정값 출처 노트), o/09 |
| share | POST | `/api/v1/share/events` | i/share-공유기록저장, o/04, o/09 |
| share | GET | `/api/v1/share/previews/{inviteToken}` | i/share-초대미리보기응답, o/04 |
| share | POST | `/api/v1/share/photos` | i/share-사진올리기, o/02, o/09 |
| share | PUT | `/api/v1/share/fundings/{fundingId}/closing-card` | i/share-마무리카드저장, o/09 |
| share | GET | `/api/v1/share/invitations/{inviteToken}/closing-card` | i/share-마무리카드조회, o/09 |
| share | POST | `/internal/v1/share/jobs/photo-cleanup` | i/share-사진정리, o/10 |

- `resume`은 운영자 내부 절차라 외부 시퀀스 없이 내부 시퀀스만 있음 (외부 05는 멈추기만 그림)  
- `invite-messages`는 문구 설정값 조회뿐이라 내부 시퀀스를 따로 두지 않음

## 3. 수정 전 불일치 목록과 조치

### 3.1 자동 대조로 찾은 것 (경로 · 코드 · 옛 이름)

| 구분 | 수정 전 | 조치 (API 기준) | 파일 |
|------|---------|-----------------|------|
| 경로 | `POST/GET /api/v1/share/thank-cards` | `PUT /api/v1/share/fundings/{fundingId}/closing-card`, `GET /api/v1/share/invitations/{inviteToken}/closing-card` | o/09 |
| 경로 | `GET /api/v1/share/previews/invitations/{inviteToken}` | `GET /api/v1/share/previews/{inviteToken}` | i/share-초대미리보기응답 |
| 경로 | `POST /internal/v1/members/jobs/retry-deletions` | `.../jobs/deletion-retry` | o/10 |
| 경로 | `POST /internal/v1/share/jobs/cleanup-photos` | `.../jobs/photo-cleanup` | o/10 |
| 경로(API만) | `GET /api/v1/share/closing-card-phrases` 없음 | 인사 문구 목록 조회 단계 추가 | o/09, i/share-마무리카드저장(노트) |
| 코드 | `FUNDING_SUSPENDED`(409) | 멈춤은 404 `FUNDING_UNAVAILABLE` | i/funding-받을곳조회 |
| 코드 | `INVALID_TRANSFER_LINK`, `OWNER_CONFIRM_REQUIRED` | `INVALID_LINK`, `SELF_CHECK_REQUIRED` (+ 계좌 `INVALID_ACCOUNT`) | o/03 |
| 코드 | `DEADLINE_OUT_OF_RANGE` | `BIRTHDAY_PASSED · BIRTHDAY_TOO_FAR · DEADLINE_IN_PAST · DEADLINE_AFTER_BIRTHDAY` | o/03 |
| 코드 | `CORRECTION_PERIOD_OVER` | `CORRECTION_CLOSED` | o/07 |
| 옛 이름 | `event: INVITE_SHARED / THANK_CARD_SHARED` | `shareType: INVITE · INVITE_DELEGATE · CLOSING_CARD`, `channel` | o/04, o/09, i/share-공유기록저장 |
| 옛 이름 | `messageId`, `cardId`, `cardUrl`, `{message, photoUrl}` (카드) | `phraseId`, `{phrase, extraLine, photoUrl, surveyUrl}` | o/09 |
| 옛 이름 | `guideMessage` | `guideCode: OVER_USUAL_GIFT` (+ `perPersonAmountRaw`) | o/02 |
| 옛 이름 | `rulesSummary` | `rules{shortfallRule, surplusRule, appliedRule}` | o/06 |
| 옛 이름 | `retriedCount`, `deletedCount`(사진 정리) | `{succeeded, failed, remaining}`, `{deletedCards, deletedPhotos, failed, skipped}` | o/10, i/share-사진정리 |

### 3.2 수동 검토로 찾은 것 (자동 대조가 잡지 못하는 상태 · 본문 · 응답 모양)

| # | 수정 전 | 조치 (API 기준) | 파일 |
|---|---------|-----------------|------|
| 1 | 입력 검증 실패 400 | 422 (`INVALID_LINK` 등, funding 에러 표준) | i/funding-받을곳저장, i/funding-보냈어요신고 |
| 2 | 멈춘 펀딩 409로 묶음 | 404 `FUNDING_UNAVAILABLE` (작성 중 · 멈춤 · 정리됨 구분 없음) | i/funding-보냈어요신고, i/funding-신고수정, i/funding-받을곳조회, o/05 |
| 3 | member-deletions 응답 204 | 200 `{deletedFundingIds, deletedCount}` | i/member-회원탈퇴, i/member-탈퇴삭제재요청, i/funding-탈퇴삭제, o/10 |
| 4 | 사진 업로드 본문에 `fundingId` | 본문 `{file, purpose}`만 | o/02, o/09 |
| 5 | 사진 업로드 응답 `{photoKey, photoUrl}` | `{photoKey, url, width, height}` | o/02, o/09 |
| 6 | 사진 업로드 415 누락 | 415 `UNSUPPORTED_MEDIA_TYPE` 분기 추가 | i/share-사진올리기, o/02, o/09 |
| 7 | 초안 만들기 본문 `{occasion}`, 기존 초안 200 누락 | `{occasion, ownerNickname}`, 200 기존 초안 분기 | o/02, i/funding-선물정보저장 |
| 8 | 목표 저장 본문 `{targetAmount}` | `{targetAmount, expectedFriendCount}`, 응답 `{..., minAmount, maxAmount}` | o/02, i/funding-선물정보저장 |
| 9 | 마감 저장 본문 `{deadlineAt}`만, "확인 필요" 노트 | `{birthday, deadlineAt}`, 노트를 API 확정으로 갱신 | o/03, i/funding-처리기준마감저장 |
| 10 | 펀딩 열기 409/422 혼합, `RULE_ACK_REQUIRED` 누락 | 422 `MISSING_ITEMS(missingFields) · RULE_ACK_REQUIRED · TARGET_OUT_OF_RANGE`, 409 `ACTIVE_FUNDING_EXISTS · YEARLY_LIMIT · DEADLINE_PASSED`, 응답 `{fundingId, status, inviteToken, inviteUrl, grade, openedAt}` | o/03, i/funding-펀딩열기 |
| 11 | 주인공 몫 409 `FUNDING_CLOSED`만 | 409 `FUNDING_NOT_OPEN · FUNDING_CLOSED`, 422 `INVALID_AMOUNT · OWNER_SHARE_TOO_LARGE`, 응답 `{ownerContribution, totalReported, progressPercent, status}` | o/03, i/funding-주인공몫채우기 |
| 12 | 신고 응답 `{reportId, editToken, progressPercent, closed}` | `+ cheerCount`, 422 · 503 `SAVE_FAILED` 분기 (`previousProgressPercent`는 9장 ADR-017로 제거) | o/05, i/funding-보냈어요신고 |
| 13 | 받을 곳 조회 응답에 `bankCode` · 안내 코드 누락 | `{type, transferLink | bankCode, bankName, accountNumber, holderName, holderNameNoticeCode, guideCode}` | o/05, i/funding-받을곳조회 |
| 14 | 정정 목록 오류 `403/409` | 404 `FUNDING_NOT_FOUND`, 409 `FUNDING_NOT_CLOSED` (403은 funding 주인공 경로에 없음) | o/07, i/funding-정정 |
| 15 | 정정 · 입금 더하기 404 · 422 분기 · 응답 필드 누락 | `REPORT_NOT_FOUND`, 422, `{report, totalReported, progressPercent, rules}` | o/07, i/funding-정정 |
| 16 | 다 받았어요 `CORRECTION_CLOSED` · 404 분기 누락(외부) | 분기 추가, 응답 `{receiptConfirmedAt, receiverDeleted, rules, surveyLinkCode}` | o/08, i/funding-다받았어요 |
| 17 | 멈추기 본문 `{reason}` | `{reasonCode, memo}` + `X-Operator-Id`, 응답 `{fundingId, status, changedAt}`, 409 `FUNDING_NOT_OPEN` · `FUNDING_NOT_PAUSED · DEADLINE_PASSED` | o/05, i/funding-펀딩멈춤 |
| 18 | 로그인 400 · 422 분기 누락 | 400 `INVALID_AUTH_CODE · NICKNAME_CONSENT_REQUIRED · INVALID_REDIRECT_URI`, 422 `VALIDATION_FAILED`, 응답 `tokenType` | o/01, i/member-카카오로그인 |
| 19 | S1-a 응답 `{fundingId, status}` | `+ nextRoute` (funding 값 → member 값 변환을 노트로 명시) | o/01, i/member-카카오로그인, i/funding-주인공화면조회 |
| 20 | 공개 요약 응답 일부 필드 · 멈춤 응답 모양 | `{fundingId, ownerMemberId, inviteToken, giftName, photoKey, status, appliedRule}`, 멈춤 `status: PAUSED`만 | o/04, o/09, i/funding-공개요약조회, i/share-* |
| 21 | 사진 정리 S2 응답 "펀딩별 존재 여부" | `items[{photoKey, referenced, fundingIds, fundingStatus, deleted}]` (예외 X-01) | o/10, i/share-사진정리 |
| 22 | DRAFT "논리 아키텍처 4상태 밖, 확인 필요" · PURGED 미표기 | `FundingStatus` 6값 확정으로 노트 갱신, 정리 상태를 `PURGED`로 표기 | i/funding-선물정보저장, i/funding-보관기한정리, o/10 |

- 그 밖에 내부 시퀀스의 "404", "409", "422 안내 문구 코드"처럼 코드 없이 상태만 적힌 응답 줄에  
  API의 `code` 값을 모두 적음 (웹 앱이 `code`로 안내 문구를 고르는 API 규칙에 맞춤)  
- `progressLevel`은 시퀀스에 남아 있지 않았음. `progressPercent` 표기와 친구 화면 100 상한 설명이 API와 같음을 확인함

## 4. 대조 방법

- 스크립트: Python 표준 라이브러리만 사용 (`re`, `glob`, `json`)  
  - yaml `paths:` 아래 들여쓰기 규칙으로 (메서드, 경로) 42개 추출  
  - 시퀀스에서 `(GET|POST|PUT|PATCH|DELETE) /api/...`, `/internal/...` 패턴 추출, 경로 변수 이름은 무시하고 비교  
  - 오류 코드: 응답 줄의 `NNN {code: X | Y}`, `오류(X)` 를 서비스별 코드표(각 yaml의 ErrorCode · ErrorResponse 설명)와 비교.  
    보내는 쪽 서비스는 외부 시퀀스에서는 화살표 왼쪽 참여자, 내부 시퀀스에서는 파일 이름 접두어로 판정  
  - 옛 이름 목록(3.1 표의 수정 전 값) 검색  
- 수동 검토: 36개 파일 전체를 API 요청 본문 · 응답 스키마 · 응답 코드별 `code`와 한 줄씩 대조 (3.2)  
- 수정 후 자동 대조 재실행 결과: 경로 0 · API만 0 · 코드 0 · 옛 이름 0

## 5. 대조 대상에서 뺀 것

- 초대 링크 `/i/{inviteToken}`: 웹 앱 주소이며 API가 아님. 외부 04에서 "초대 링크(/i/{inviteToken}) 열기 - 웹 앱 주소, API 아님"으로 표기를 바꿈  
- 카카오 외부 주소(`https://kauth.kakao.com/...`, `https://kapi.kakao.com/...`): 외부 시스템 호출, wishmoa API 아님

## 6. PlantUML 문법 검사

- 방법: 공통 브리프 절차 (`.temp/`에 복사 → `check-plantuml.sh` → 종료 코드 확인 → 임시 파일 삭제)  
- 결과: 36개 파일 모두 종료 코드 0 (수정 35개 + 수정하지 않은 1개)

## 7. 남은 예외 (시퀀스 불일치 아님, API 보완 후보 · 판단 기록) — 처리 결과는 8.2

| ID | 내용 | 영향 | 권장 |
|----|------|------|------|
| X-01 | `photo-key-status` 응답이 사진 키별 결과만 줌. 요청의 `fundingIds`에 대한 "펀딩 존재 여부" 결과 필드가 없음. 마무리 카드의 PURCHASE 사진은 funding이 참조하지 않으므로 카드의 펀딩 삭제를 판단할 근거가 없음 | 탈퇴 · 정리된 펀딩의 마무리 카드 삭제(NFR-SYS-070)가 보류됨. i/share-사진정리에 "보완 전까지 카드는 지우지 않음"으로 표기 | funding API에 `fundings[{fundingId, exists, status}]` 응답 추가 또는 카드 정리 전용 조회 추가 (API 담당 판단) |
| X-02 | 로그인 이동 대상 값 이름이 두 API에서 다름: funding `FUNDING_HOME · CLOSED_CORRECTION · GIFT_CREATE`, member `FUNDING_HOME · FUNDING_CLOSED · GIFT_NEW` | 기능 문제 없음. member가 바꿔 전달 (o/01, i/member-카카오로그인 노트) | 한쪽 이름으로 통일 검토 |
| X-03 | `FundingOwnerResponse.receiver`가 `nullable`이면서 `ReceiverSummaryResponse.deleted`도 있음. 받을 곳 삭제 뒤 어느 쪽으로 주는지 명세에 없음 | o/08에 "`{..., deleted: true}` 또는 null"로 둘 다 표기 | 삭제 뒤 표현 하나로 확정 |
| X-04 | funding 주인공 경로의 409 · 422는 공통 응답(Conflict · UnprocessableEntity)을 참조해 작업별 `code`가 명세에 없음 | 시퀀스는 `ErrorCode` 목록에서 아키 판단으로 고름: 주인공 몫 `FUNDING_NOT_OPEN · FUNDING_CLOSED`, 열기 시 마감 지남 `DEADLINE_PASSED`, 멈추기 `FUNDING_NOT_OPEN`, 되돌리기 `FUNDING_NOT_PAUSED · DEADLINE_PASSED` [아키 판단] | 작업별 409 · 422 예시를 명세에 추가 |
| X-05 | 내부 호출 토큰 불일치 코드가 서비스마다 다름: funding `INTERNAL_TOKEN_INVALID`, member · share `UNAUTHORIZED` | 시퀀스는 각 API 그대로 따름 | 공통 코드로 통일 검토 |
| X-06 | share는 허용 값 밖(종류 · 통로 · 용도)을 400, 필수 값 누락 · 형식 오류를 422로 나눔. funding · member는 입력 오류를 422로 통일 | 시퀀스는 API 그대로 따름 (i/share-공유기록저장, i/share-사진올리기) | 서비스 간 입력 오류 상태 통일 검토 |
| X-07 | 펀딩 열기 시점에 마감 시각이 지난 경우의 코드가 열기 API 설명(422: 빠진 항목 · 확인 체크 · 목표 범위)에 없음 | X-04와 같이 409 `DEADLINE_PASSED`로 둠 [아키 판단] | 열기 API 설명에 명시 |

## 8. 통합 검증 (Phase 2/Step 3)

- 작성: 아키 (2026-12-11, 클래스 설계 3단계)  
- 대상: API 3개, 시퀀스 36개, 클래스 PlantUML 7개, `docs/design/class/package-structure.md`  
- 원칙: 1 ~ 6장과 달리 이번 단계는 작은 비용으로 맞출 수 있는 API 쪽 차이를 API에서 고침.  
  유저스토리에 없는 기능은 추가하지 않음(최소 변경)

### 8.1 결과 요약

| 항목 | 결과 |
|------|------|
| 4자 대조 (API 작업 ↔ Router 함수 ↔ simple 매핑표 ↔ 시퀀스 경로) | 42 · 42 · 42 · 42, 불일치 0 |
| 오류 코드 대조 (서비스 코드표 + 작업별 상태 · code) | 시퀀스 코드 182건, 불일치 0 |
| swagger-cli validate | `funding-api.yaml` · `member-api.yaml` · `share-api.yaml` 3개 모두 valid |
| PlantUML 문법 검사 (수정 파일) | 22개 모두 종료 코드 0 (8.4) |
| 남은 예외 | 0건 (고치지 않은 판단 1건은 8.2 X-06에 이유 기록) |

### 8.2 예외 처리 결과 (7장 X-01 ~ X-07)

| ID | 처리 | 바꾼 내용 | 반영 파일 |
|----|------|-----------|-----------|
| X-01 | 해결 (API 변경) | `PhotoKeyStatusResponse.fundings[{fundingId, exists, status}]` 추가(`FundingExistenceItem`). exists = 펀딩 행 있고 PURGED 아님. 요청 `photoKeys` 0 ~ 500개 · `fundingIds` 최대 500개, 둘 다 비면 422. share는 exists = false 펀딩의 마무리 카드와 카드 사진을 지움(NFR-SYS-070 보류 해제) | funding-api.yaml, i/share-사진정리, i/funding-공개요약조회, o/10, funding.puml(`FundingExistence`, `classify_fundings`, `find_by_ids`, DTO), funding-simple.puml, share.puml(`FundingExistence`, `PhotoKeyStatusResult`, 포트 · 규칙 · 어댑터 반환형), share-simple.puml |
| X-02 | 해결 (API 변경) | member `nextRoute`를 funding 값으로 통일: `FUNDING_HOME · CLOSED_CORRECTION · GIFT_CREATE` (`FUNDING_CLOSED`는 funding 오류 코드와 이름이 겹쳐 버림). member는 값 변환 없이 그대로 전달, 조회 실패만 `GIFT_CREATE` | member-api.yaml, member.puml, i/member-카카오로그인, o/01 |
| X-03 | 해결 (API 변경) | 받을 곳 삭제 뒤 `receiver = null`로 확정. 삭제는 행 자체를 지우므로 `ReceiverSummaryResponse.deleted` 제거. 미입력과 삭제는 `status` · `receiptConfirmedAt`으로 구분 | funding-api.yaml, funding.puml(`ReceiverSummary`, `ReceiverSummaryResponse`, 저장소 Note), o/08, i/funding-주인공화면조회 |
| X-04 | 해결 (API 변경) | funding 공통 `Conflict` · `UnprocessableEntity` 참조 31곳을 작업별 409 · 422 응답(설명 `code = ...` + code별 examples)으로 바꾸고 공통 응답 2개 삭제. 정정 404에 `REPORT_NOT_FOUND`, 친구 신고 409에 `PARTICIPANT_LIMIT` 예시 추가 | funding-api.yaml |
| X-05 | 해결 (API 변경) | member · share에 `InternalUnauthorized`(`INTERNAL_TOKEN_INVALID`) 응답 추가, `/internal/**` 401이 이를 참조. 세 서비스 InternalTokenGuard 코드 동일 | member-api.yaml, share-api.yaml, common-base.puml, member.puml, share.puml, i/member-탈퇴삭제재요청, i/share-사진정리 |
| X-06 | 부분 해결 | share 입력 오류 400(`INVALID_SHARE_EVENT` · `INVALID_PHOTO_REQUEST` · `INVALID_PHRASE` · `INVALID_PHOTO_KEY`)을 422로 통일. member 로그인 400(`INVALID_AUTH_CODE` · `NICKNAME_CONSENT_REQUIRED` · `INVALID_REDIRECT_URI`)은 그대로 둠 — 입력 형식 오류가 아니라 OAuth 인가 요청 오류이며 OAuth 2.0(RFC 6749 5.2) 오류 응답 관례가 400임. 웹 앱은 `code`로 분기하므로 영향 없음 [아키 판단] | share-api.yaml, share.puml, i/share-공유기록저장 · 사진올리기 · 마무리카드저장, o/02, o/09 |
| X-07 | 해결 (API 변경) | 펀딩 열기 409 = `ACTIVE_FUNDING_EXISTS · YEARLY_LIMIT · DEADLINE_PASSED`, 422 = `MISSING_ITEMS · RULE_ACK_REQUIRED · TARGET_OUT_OF_RANGE · VALIDATION_FAILED`를 명세에 적음 | funding-api.yaml |

### 8.3 그 밖의 통합 검증 항목

| 항목 | 처리 |
|------|------|
| (b) funding Router 3개 | `package-structure.md`에서 `receiver_api.py` · `job_api.py`를 지우고 `funding_api.py`(FundingRouter 14) · `invitation_api.py`(InvitationRouter 7) · `internal_api.py`(InternalRouter 10)로 통합. 시퀀스 참여자 `ReceiverRouter`(i/funding-받을곳저장) → FundingRouter, `JobRouter`(i/funding-마감일괄종료 · 보관기한정리) → InternalRouter로 맞춤 |
| (c) Clock · UoW 사용 범위 | common-base.puml 포트 계약 Note와 `package-structure.md`의 "funding만" 문구를 "3개 서비스"로 고치고, member · share의 `ports.py` · `system_clock.py` · `sql_unit_of_work.py`를 패키지 구조에 추가 |
| (d) member-deletions 성공 응답 | API 200 `{deletedFundingIds, deletedCount}`와 시퀀스 4개(i/funding-탈퇴삭제, i/member-회원탈퇴, i/member-탈퇴삭제재요청, o/10) · member.puml이 모두 일치함을 확인. 시퀀스의 204는 `DELETE /api/v1/members/me`(API 204) 응답이라 정상. 수정 없음 |
| 패키지 · Router 이름 | member · share 시퀀스의 `presentation/{영역}_api` 표기와 패키지 구조의 `{영역}_api.py` → `{영역}Router` 대응을 패키지 구조 트리에 적음 |

### 8.4 검사 방법과 결과

- 대조 스크립트(Python 표준 라이브러리 + PyYAML)  
  - API: yaml에서 작업 42개(메서드 · 경로 · `x-controller`)와 응답 상태별 code(examples · example · 설명의 코드) 추출  
  - simple 매핑표: `*-simple.puml` Note의 `[Router.]함수: 메서드 경로` 42줄  
  - Router 함수: 상세 클래스 `*Router <<module>>`의 공개 함수 42개  
  - 시퀀스: 36개 파일의 `메서드 /api|/internal 경로`, 응답 줄 `NNN {code: X | Y}` 182건.  
    보내는 서비스는 내부 시퀀스 = 파일 접두어, 외부 시퀀스 = 화살표 왼쪽 참여자. 작업별 대조는 그 서비스로 들어온  
    마지막 요청에 묶음  
  - 검사 내용: simple ↔ API 작업 1:1, simple Router = `x-controller`, simple 함수가 Router에 있음, Router에만 있는 함수 없음,  
    API 작업마다 시퀀스 1개 이상, 시퀀스에만 있는 경로 없음, code가 서비스 코드표 · 작업별 상태 code 안에 있음  
  - 오검출 확인: 일부러 틀린 값 3개(작업 밖 409 code, 400 상태, simple 함수 이름)를 넣은 복사본에서 4건 모두 검출됨  
- 결과: 4자 불일치 0, 코드 불일치 0  
- PlantUML: 수정한 PlantUML 22개(클래스 6, 시퀀스 16)를 공통 브리프 절차로 검사. 결과는 아래 표

| 구분 | 파일 | 종료 코드 |
|------|------|-----------|
| 클래스 | common-base, funding, funding-simple, member, share, share-simple | 6개 모두 0 |
| 시퀀스 (내부) | funding-공개요약조회 · 마감일괄종료 · 받을곳저장 · 보관기한정리 · 주인공화면조회, member-카카오로그인 · 탈퇴삭제재요청, share-공유기록저장 · 마무리카드저장 · 사진올리기 · 사진정리 | 11개 모두 0 |
| 시퀀스 (외부) | 01, 02, 08, 09, 10 | 5개 모두 0 |

### 8.5 데이터 설계로 넘기는 점

- funding `FundingRepositoryPort.find_by_ids`: 펀딩 ID 목록 조회(최대 500개) — 기본 키 조회로 충분  
- 받을 곳 삭제는 행 삭제(소프트 삭제 표시 없음). "삭제 여부" 컬럼을 두지 않음 (X-03)  
- 마무리 카드 정리는 funding `exists = false` 결과로만 지움. share 카드 테이블에 펀딩 외래 키를 두지 않음(서비스별 스키마)  

## 9. HighLevel 리뷰 반영 API 변경 (2026-12-11, ADR-017 목표 금액 역산 방지)

- 배경: 가디언 HighLevel 리뷰 [높음] — 친구용 응답 조합(금액 확인 · 신고 422 · 신고 전후 %)으로 목표 금액 역산 가능  
- 원칙 예외: 이번에는 API를 먼저 고치고 시퀀스 · 클래스 · 데이터 설계를 API에 맞춤(HighLevel 13.2.5)

| # | API 변경 | 맞춘 파일 |
|---|---------|----------|
| 1 | `AmountCheckResponse` = `{needsConfirm}` 한 비트(목표 50% 초과 또는 공통 확인 금액 이상, 남은 금액 조건 없음). `acceptable` · `reasonCode` · `exceedsRemaining` 제거. 범위 밖은 422 `INVALID_AMOUNT`(공개 상수 기준) | o/05, i/funding-친구용요약조회, class/funding.puml(`AmountCheck`, `check_amount`) |
| 2 | 신고 · 수정 금액 상한 = 공통 상한(목표 금액 위쪽 한도와 같은 값). 목표 금액 기준 422 없음 | i/funding-보냈어요신고, i/funding-신고수정, class(`validate_amount_range`) |
| 3 | 친구용 `progressPercent` 구간값(9.3에서 10 → 20 단위로 바꿈), `ReportCreateResponse.previousProgressPercent` 제거 | o/05, i/funding-친구용요약조회 · 보냈어요신고 · 신고수정, class(`friend_progress_step`) |
| 4 | 신고 수정 409 `EDIT_LIMIT_REACHED`(신고 1건당 3회, 설정) 추가, `ErrorCode` enum 추가 | o/05, i/funding-신고수정, class(`Report.edit_count`, `check_edit_count`), database/funding-schema.md(`report.edit_count`) |
| 5 | 펀딩별 24시간 금액 확인 상한 초과 시 `needsConfirm` 항상 true | i/funding-친구용요약조회, class(`ActivityLogPort.count_recent`), database(`idx_activity_log_funding_event`) |

- 경로(메서드+경로) 변경 없음: 42개 그대로. 추가된 오류 코드는 `EDIT_LIMIT_REACHED` 1개  
- 옛 이름 검색(`exceedsRemaining` · `previousProgressPercent` · `acceptable` · `AMOUNT_TOO_LARGE`): 시퀀스 · 클래스 0건 (9.1)  
- 검사: swagger-cli validate funding-api.yaml 통과, 수정한 PlantUML 4개 + funding.puml · funding-erd.puml 종료 코드 0 (9.1)

### 9.1 검사 결과 (2026-12-11 실행)

| 검사 | 대상 | 결과 |
|------|------|------|
| swagger-cli validate | api/funding-api.yaml | `funding-api.yaml is valid` |
| check-plantuml.sh | i/funding-친구용요약조회 · 보냈어요신고 · 신고수정, o/05, class/funding.puml, database/funding-erd.puml | 6개 모두 종료 코드 0 |
| 옛 이름 검색 | sequence · class · api | 0건 |
| DDL 재실행 | database/funding-schema.md 2장(postgres:16-alpine 임시 컨테이너) | 1회 · 재실행 종료 코드 0 |

### 9.3 가디언 재리뷰 보완 (2026-12-11, ADR-017 #4 본인 수정 역산 경로 차단)

- 배경: 가디언 재리뷰 — 요약 + 신고 1 + 수정 3(5회 호출)으로 목표 20만 원 이상 40건 중 29건 ±10% 역산  
- 결정: 친구용 %는 ① 친구 신고를 처음 신고 금액으로만 셈 ② 신고 · 수정 응답과 내 신고 헤더가 맞는 요약은 본인 신고 제외  
  ③ 20 단위 구간값. 권장안 ①만으로는 토큰 없는 요약(저장소 초기화)으로 우회되어 처음 신고 금액 기준을 더함(HL 13.2.5)

| # | API 변경 | 맞춘 파일 |
|---|---------|----------|
| 6 | 친구용 `progressPercent` `multipleOf: 20`(0 · 20 · 40 · 60 · 80, 100은 목표 도달 종료 때만). 요약 · 신고 응답 · 수정 응답 3곳 | o/05, i/funding-친구용요약조회 · 보냈어요신고 · 신고수정, class(`friend_progress_step`) |
| 7 | 초대 요약에 선택 헤더 `X-Report-Id` · `X-Edit-Token` 추가(맞으면 본인 신고 제외, 틀려도 403 없이 토큰 없는 요청과 같게) | i/funding-친구용요약조회(ReportRepositoryPort · EditTokenPort 참여자 추가), class(`InvitationService.get_summary`, `InvitationRouter.get_invitation_summary`) |
| 8 | 친구용 합계 = 주인공 몫 + 직접 더한 금액 + 친구 신고(ACTIVE) `first_amount` 합. 수정은 `amount`만 바꾸고 `first_amount`는 그대로 | i/funding-보냈어요신고 · 신고수정, class(`Report.first_amount`, `ReportTotals.friend_first_total` · `friend_view_total`), database(`report.first_amount`, `ck_report_first_amount`) |

- 경로(메서드+경로) 변경 없음: 42개 그대로. 오류 코드 추가 없음  
- 검사(2026-12-11 실행): swagger-cli validate `funding-api.yaml is valid` · PlantUML 6개(i/친구용요약조회 · 보냈어요신고 · 신고수정,  
  o/05, class/funding.puml, database/funding-erd.puml) 종료 코드 0 · DDL 1회 · 재실행 종료 코드 0(`ck_report_first_amount` 생성 확인) ·  
  sequence/inner · outer · class · api의 "10 단위" · `multipleOf: 10` 검색 0건
