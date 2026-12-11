# 외부 연동 목록 - 생일 선물 펀딩 서비스 (가칭, wishmoa)

- 작성: 아키 (소프트웨어 아키텍트), 2026-12-11, `/npd:design` Phase 3 / Step 3  
- 독자: 개발팀(데브-백 · 데브-프론트), DevOps(파이프)  
- 용도: `/npd:develop` Phase 0의 크리덴셜 · 환경변수 일괄 준비, 개발 · 테스트 단계의 미검증 연동 추적  
- 실제 키 · 시크릿 값은 이 문서에 적지 않음. 이름과 발급처만 기록함

## 0. 결론 요약

- 외부 연동 11개(필수 10, 선택 1). 크리덴셜이 필요 없는 외부 참여자 2개(N-01 · N-02)는 별도 표로 추적  
- 앱이 직접 쓰는 외부 크리덴셜은 **카카오 키 4종뿐**(REST API 키 · 클라이언트 시크릿 · 어드민 키 · JavaScript 키).  
  AWS 연동은 정적 키 없이 EKS Pod Identity · GitHub Actions OIDC 역할로 인증  
- 팀이 직접 만들어 넣는 비밀값 4종(DB 접속 정보, 내부 호출 토큰, JWT 서명 키, 수정 토큰 서명 키)은 3.2에 정리  
- 결제 · 정산 · 송금 연동 0개(돈은 친구 송금 앱 → 주인공 계좌로 바로 감, NFR-13). LLM · AI 연동 0개(PRD WN-07)  
- 시퀀스 설계서 36개의 외부 참여자 전수 대조 결과: 누락 0건(6장)

---

## 1. 요약

- 외부 연동 수: 11개 (필수 10, 선택 1)  
- 크리덴셜 불필요 외부 참여자: 2개 (N-01 친구의 송금 앱, N-02 링크 미리보기 수집기)  
- v0.1 해당 없음(확장 후보): 1개 (X-01 LLM)  
- 제공자 선택 방식: 자동 진행(권장안 적용). 근거는 4장  
- 검토한 입력  
  - 시퀀스: `docs/design/sequence/outer/01 ~ 10`, `docs/design/sequence/inner/*.puml` 26개  
  - 클래스: `docs/design/class/common-base.puml`, `member.puml`, `funding.puml`, `share.puml`(Settings · 어댑터)  
  - `docs/design/high-level-architecture.md` 1.2 · 6.1 · 7장 · 8장 · 10장 · 11장 · ADR-015  
  - `docs/design/logical-architecture.md` 외부 시스템 · 지원 구성요소, `docs/design/ai-service-design.md`

---

## 2. 외부 연동 목록

### 2.1 크리덴셜 · 설정이 필요한 외부 연동

| ID | 분류 | 제공자 | 용도 (관련 유저스토리) | 호출 서비스 | 필수 여부 |
|----|------|--------|------------------------|-------------|----------|
| EXT-01 | 인증 Provider | 카카오 로그인 REST API | 인가 코드 → 토큰 교환, 회원 번호 · 닉네임 조회, 탈퇴 시 연결 끊기 (UFR-MEM-010 · 020, 탈퇴 흐름 F10) | `member` | 필수 |
| EXT-02 | 인증 · 메시징(공유) | 카카오 JavaScript SDK | 로그인 인가 화면 이동, 카카오톡 공유 `Kakao.Share.sendDefault` (UFR-MEM-010, 초대 F4, 감사 인사 F9) | 웹 앱 | 필수 |
| EXT-03 | 보안(키 관리) | AWS KMS 고객 관리형 키 1개 | 받을 곳(송금 링크 · 계좌번호) 봉투 암호화 · 복호화 (UFR-RECV-010 · 020, NFR-09) | `funding` | 필수 |
| EXT-04 | 스토리지 | Amazon S3 (사진 버킷 · 웹 앱 버킷) | 처리된 사진 저장 · 삭제(F2 · F9 · F10), 웹 앱 정적 파일 제공 | `share`, CI | 필수 |
| EXT-05 | CDN | Amazon CloudFront + CloudFront Function | 웹 앱 · 사진 제공, 초대 링크 수집기 판별(ADR-009), 지운 사진 캐시 무효화 | `share`, CI | 필수 |
| EXT-06 | 클라우드(설정 저장소) | AWS SSM Parameter Store | 한도 · 기한 정책값(funding), 초대 · 카드 문구 설정(share). 재배포 없이 변경 | `funding`, `share` | 필수 |
| EXT-07 | 클라우드(비밀값 저장소) | AWS Secrets Manager + External Secrets | 비밀값 보관 → Pod 환경변수 주입(3.2 비밀값 전부) | 전 서비스, Lambda 인가자 | 필수 |
| EXT-08 | 클라우드(관계형 DB) | Amazon RDS for PostgreSQL | 운영 · 검증 데이터 저장(스키마 `member` · `funding` · `share`). 로컬은 docker-compose로 대체 | 전 서비스 | 필수 |
| EXT-09 | 클라우드(API 진입) | Amazon API Gateway REST API + Lambda 인가자 + AWS WAF | 경로 라우팅, JWT 검증 후 `X-Member-Id` 주입, 요청 비율 제한 RL-01 ~ RL-04 | 웹 앱 → 전 서비스 | 필수 |
| EXT-10 | 클라우드(배포 기반) | AWS 계정 · Amazon ECR · Amazon EKS · GitHub Actions OIDC | 이미지 저장 · 클러스터 배포, 운영자 내부 경로 접근(IAM + `kubectl`) | CI/CD, 운영자 | 필수 |
| EXT-11 | 클라우드(도메인 · 인증서 · 알림) | Amazon Route 53 + AWS Certificate Manager + Amazon SNS 이메일 | 서비스 도메인 · TLS 인증서, 상태 확인, 운영자 장애 알림(NFR-SYS-010) | DevOps, CloudWatch 경보 | 선택 |

- EXT-11 선택 사유: 도메인이 없어도 CloudFront · API Gateway 기본 주소로 개발 · 검증 가능. 시범 운영 전에는 준비 필요  
- 카카오 EXT-01 · EXT-02는 **같은 카카오 개발자 앱 1개**의 키를 나눠 씀(운영 앱 1개 + 개발용 테스트 앱 1개)

### 2.2 크리덴셜이 필요 없는 외부 참여자 (추적용)

| ID | 참여자 | 연동 방식 | 크리덴셜 · 환경변수 | 근거 |
|----|--------|----------|--------------------|------|
| N-01 | 친구의 송금 앱 | 웹 앱이 주인공이 붙인 송금 앱 링크를 열기만 함. 서버 호출 · 결과 수신 없음 | 없음 | outer 05, NFR-13 (결제 · 정산 금지) |
| N-02 | 링크 미리보기 수집기(카카오톡 등) | 수집기가 초대 링크를 요청 → CloudFront Function이 User-Agent로 판별 → `share` 미리보기 경로 | 없음 (수집기 판별 목록은 CloudFront Function 코드에 포함) | outer 04, inner `share-초대미리보기응답`, ADR-009 |

### 2.3 v0.1 해당 없음 (확장 후보)

| ID | 분류 | 후보 제공자 | 용도 | 환경변수(도입 시) | 발급처 | 상태 |
|----|------|------------|------|------------------|--------|------|
| X-01 | LLM | Anthropic Claude API (Claude Haiku 5.5). 대안: Amazon Bedrock 경유 | 선물 사진 이름 · 가격 읽기, 나쁜 글 거르기 | `ANTHROPIC_API_KEY` (`ai` 서비스만 읽음) | https://console.anthropic.com/settings/keys | v0.1 해당 없음 |

- 근거: `ai-service-design.md` 0장 · 2장(1순위 모델), HLA 9장 "외부 AI API 호출 0개". 지금 발급 · 준비하지 않음

---

## 3. 크리덴셜 · 환경변수

- 환경변수 이름은 클래스 설계서 `Settings` 필드를 대문자로 바꾼 이름(pydantic-settings 규칙). 같은 연동은 서비스 간 같은 이름  
- AWS 연동은 boto3 기본 이름(`AWS_DEFAULT_REGION`, 로컬 대체 시 `AWS_ENDPOINT_URL`)을 씀. 운영에서 자격 증명 환경변수는  
  EKS Pod Identity가 자동 주입하므로 직접 넣지 않음

### 3.1 외부 연동별

| ID | 필요 크리덴셜 | 환경변수 | 발급처 (콘솔 경로) | 테스트 대체 수단 |
|----|--------------|----------|--------------------|-----------------|
| EXT-01 | REST API 키, 클라이언트 시크릿, 어드민 키 (비밀값 3종) | `KAKAO_REST_API_KEY`, `KAKAO_CLIENT_SECRET`, `KAKAO_ADMIN_KEY`, `KAKAO_AUTH_BASE_URL`, `KAKAO_API_BASE_URL`, `ALLOWED_REDIRECT_URIS` | https://developers.kakao.com/console/app → 앱 → 앱 키 (REST · 어드민) / 카카오 로그인 → 보안 (Client Secret) / 카카오 로그인 → Redirect URI 등록 | 카카오 개발자 콘솔 "테스트 앱"(운영 앱과 분리, 팀원만 로그인). 단위 · 통합 시험은 `KakaoAuthPort` 가짜 구현, 로컬은 `KAKAO_*_BASE_URL`을 모의 서버로 바꿔 대체 |
| EXT-02 | JavaScript 키 (공개 값, 등록 도메인에서만 동작) | `VITE_KAKAO_JS_KEY` (빌드 시점) | https://developers.kakao.com/console/app → 같은 앱 → 앱 키 (JavaScript 키) / 플랫폼 → Web 사이트 도메인 등록 | 테스트 앱 JavaScript 키 + `http://localhost:{port}` 도메인 등록. 공유는 링크 복사 · 기본 공유 창으로 대체 가능 |
| EXT-03 | IAM 역할(`funding` Pod Identity, `kms:Encrypt` · `kms:Decrypt` · `kms:GenerateDataKey`) | `KMS_KEY_ID`, `AWS_DEFAULT_REGION` | AWS 콘솔 → KMS → 고객 관리형 키 → 키 생성(대칭, 별칭 `alias/wishmoa-receiver-{env}`) | 로컬 · CI: `KeyCipherPort` 가짜 구현(로컬 고정 키) 또는 LocalStack KMS(`AWS_ENDPOINT_URL`). dev 환경은 별도 키 |
| EXT-04 | IAM 역할(`share`: 사진 버킷 `s3:PutObject` · `s3:DeleteObject`), CI 역할(웹 앱 버킷 쓰기) | `PHOTO_BUCKET`, `PHOTO_CDN_BASE_URL`, `AWS_DEFAULT_REGION` / CI: `WEB_BUCKET` | AWS 콘솔 → S3 → 버킷 만들기(공개 차단, 버전 관리 끔) | 로컬 · CI: MinIO 또는 LocalStack S3(`AWS_ENDPOINT_URL`), 단위 시험은 `PhotoStoragePort` 가짜 구현 |
| EXT-05 | IAM 역할(`share`: `cloudfront:CreateInvalidation`), CI 역할(웹 앱 무효화) | `CDN_DISTRIBUTION_ID`, `INVITE_BASE_URL`, `PHOTO_BASE_URL` (funding) / CI: `WEB_DISTRIBUTION_ID` | AWS 콘솔 → CloudFront → 배포 생성(OAC) / CloudFront → 함수 | 로컬: 무효화 가짜 구현(호출 기록만), 웹 앱은 Vite 개발 서버. 수집기 판별은 CloudFront Function 테스트 기능으로 확인 |
| EXT-06 | IAM 역할(`funding` · `share`: `ssm:GetParametersByPath`) | `POLICY_PARAMETER_PREFIX`, `POLICY_CACHE_SECONDS` (funding) / `CONTENT_PARAMETER_PREFIX`, `CONTENT_CACHE_SECONDS` (share, 로컬 · CI는 `CONTENT_CONFIG_PATH` 파일) | AWS 콘솔 → Systems Manager → Parameter Store (경로 `/wishmoa/{env}/funding/` · `/wishmoa/{env}/share/`) | 로컬 · CI: 저장소 안 기본값 파일(비밀값 아님) 구현체 또는 LocalStack SSM |
| EXT-07 | IAM 역할(External Secrets Operator: `secretsmanager:GetSecretValue`, 경로 `wishmoa/{env}/*`) | 3.2 비밀값 전부 + Lambda 인가자 `JWT_VERIFY_KEY_SECRET_ID` | AWS 콘솔 → Secrets Manager → 새 보안 암호 저장 (이름 `wishmoa/{env}/{service}`) | 로컬: Git 제외 `.env` 파일(값은 팀원이 직접 생성). CI: 시험용 임시 값을 워크플로에서 생성 |
| EXT-08 | DB 계정(서비스별 3개, 자기 스키마만) | `DB_DSN`, `DB_SCHEMA` | AWS 콘솔 → RDS → 데이터베이스 생성(PostgreSQL, 단일 AZ). 계정 비밀번호는 3.2 | 로컬 · CI: docker-compose PostgreSQL 컨테이너(가이드상 제외 대상이나 운영 RDS 추적을 위해 기재) |
| EXT-09 | IAM(인가자 Lambda 실행 역할), VPC Link | 웹 앱 `VITE_API_BASE_URL`, Lambda `JWT_VERIFY_KEY_SECRET_ID` | AWS 콘솔 → API Gateway → REST API / Lambda → 함수 / WAF & Shield → Web ACL | 로컬: 개발용 프록시가 JWT 검증 후 `X-Member-Id` 주입(개발 단계 구현 시 확정, 검토 필요). WAF는 dev 단계에서 확인 |
| EXT-10 | AWS 계정, GitHub Actions OIDC 역할 ARN, 운영자 IAM 사용자 · 역할 | CI: `AWS_ROLE_ARN`, `AWS_ACCOUNT_ID`, `AWS_DEFAULT_REGION`, `ECR_REGISTRY`, `EKS_CLUSTER_NAME` (GitHub 저장소 변수) | AWS 콘솔 → IAM → ID 제공업체(token.actions.githubusercontent.com) · 역할 / ECR → 리포지토리(`pf/wishmoa-*`) / EKS → 클러스터 / GitHub → Settings → Secrets and variables → Actions | 로컬: docker-compose + `run-backend.py`. 클러스터 검증은 `wishmoa-dev` 네임스페이스 |
| EXT-11 | 도메인 소유, 인증서(ACM, CloudFront용은 us-east-1), SNS 구독 이메일 | `SERVICE_DOMAIN`, `API_DOMAIN`, `ALERT_EMAIL` (IaC · 매니페스트 변수) | AWS 콘솔 → Route 53 → 도메인 등록 · 호스팅 영역 / Certificate Manager → 인증서 요청 / SNS → 주제 · 구독 | 도메인 없이 CloudFront · API Gateway 기본 주소 사용. 알림은 dev 경보를 팀 이메일로 시험 |

### 3.2 팀이 직접 만드는 비밀값 (Secrets Manager 보관)

| 비밀값 | 환경변수 | 사용 서비스 | 만드는 방법 | 근거 |
|--------|----------|-------------|------------|------|
| DB 접속 정보(서비스별 계정 · 비밀번호) | `DB_DSN` | `member` · `funding` · `share` 각자 | RDS 생성 후 서비스별 계정 생성, 비밀번호는 무작위 32자 이상 | `common-base.puml` Settings |
| 내부 호출 토큰 | `INTERNAL_TOKEN` | 3개 서비스 + CronJob(`wishmoa-job-trigger`) | `openssl rand -hex 32` 등으로 생성, 환경별 다른 값 | `common-base.puml` InternalTokenGuard |
| JWT 서명 키 | `JWT_SIGNING_KEY` (member), `JWT_VERIFY_KEY_SECRET_ID` (Lambda 인가자) | `member` 발급, 인가자 검증 | ADR-015 권장안 ES256이면 개인 키 PEM(member) · 공개 키(인가자) 분리. HS256이면 무작위 256비트 공유 | `member.puml` JwtTokenIssuer, HLA 13.2.4 |
| 수정 토큰 서명 키 | `EDIT_TOKEN_SECRET` | `funding` | 무작위 256비트 | `funding.puml` HmacEditTokenSigner |

- 카카오 비밀값 3종(EXT-01)도 같은 Secrets Manager 이름(`wishmoa/{env}/member`)에 함께 보관  
- 운영 · dev 환경은 모든 비밀값을 다른 값으로 만듦(HLA 7.2.1 "운영과 비밀값 공유 안 함")

### 3.3 비밀값이 아닌 설정 (ConfigMap · 빌드 변수, 참고)

- 공통: `SERVICE_NAME`, `APP_ENV`, `LOG_LEVEL`, `FUNDING_BASE_URL`(member · share), `INTERNAL_TIMEOUT_SECONDS`(2.0),  
  `INTERNAL_RETRY_COUNT`(1)  
- member: `KAKAO_TIMEOUT_SECONDS`(2.0), `KAKAO_RETRY_COUNT`(1), `JWT_EXPIRES_SECONDS`(604800),  
  `DELETION_RETRY_BATCH_SIZE`, `DELETION_ALERT_THRESHOLD`  
- share: `STORAGE_TIMEOUT_SECONDS`(5.0), `PHOTO_MAX_BYTES`(10MB), `PHOTO_MAX_LONG_EDGE`, `PHOTO_JPEG_QUALITY`,  
  `PHOTO_PROCESS_TIMEOUT_SECONDS`(10), `CLEANUP_BATCH_SIZE`, `CLEANUP_GRACE_HOURS`  
- 괄호 값은 시퀀스 · HLA에 적힌 값. 나머지 기본값은 개발 단계에서 정함

---

## 4. 제공자 선택 근거 (자동 진행 적용)

- 자동 진행 모드 규칙에 따라 사용자 질문 없이 권장 제공자를 적용함. 비교 기준: 기능 적합성, 비용(무료 사용량 포함),  
  국내 서비스 여부, 테스트 대체 수단, 설계서의 기존 선택

| ID | 선택 제공자 | 대안 | 선택 근거 |
|----|------------|------|----------|
| EXT-01 | 카카오 로그인 | 네이버 로그인, Apple · Google 로그인, Amazon Cognito | 기획 확정 사항("카카오로 시작하기", UI/UX 담당자 결정). 친구 모임이 카카오톡 단톡방 중심이라 가입 마찰 최소. 무료 · 테스트 앱 제공. Cognito는 카카오를 기본 지원하지 않아 사용자 지정 OIDC 구성이 추가로 필요해 제외 |
| EXT-02 | 카카오 JavaScript SDK | 링크 복사 · Web Share API만 사용 | 초대가 단톡방에서 일어나는 흐름(outer 04)이 핵심. 무료. 대안은 SDK 장애 시 대체 경로로 함께 유지 |
| EXT-03 | AWS KMS | 앱 내부 고정 키(AES), HashiCorp Vault | 키가 앱 · DB 밖에 있어 DB 유출만으로 복호화 불가(NFR-09). 월 약 2달러(HLA 7.2.5). Vault는 운영 부담 과다 |
| EXT-04 | Amazon S3 | Cloudflare R2, Supabase Storage(프로토타입) | CLOUD=AWS, S3 게이트웨이 엔드포인트로 NAT 비용 없음, CloudFront OAC와 바로 연결. 프로토타입 저장소는 옮기지 않음(ADR-012) |
| EXT-05 | Amazon CloudFront | Cloudflare CDN, Netlify(프로토타입) | S3 · ACM · WAF와 같은 계정 관리, 무료 사용량(월 1TB) 안, CloudFront Function으로 수집기 판별(ADR-009) |
| EXT-06 | AWS SSM Parameter Store | AWS AppConfig, ConfigMap만 사용 | 표준 등급 무료, 변경 이력 제공, 재배포 없이 한도 변경(External Configuration Store 패턴). AppConfig는 배포 전략 기능이 시범 운영 규모에 과함 |
| EXT-07 | AWS Secrets Manager + External Secrets | Kubernetes Secret 직접 관리, Sealed Secrets | 저장소 · 이미지에 비밀값 0(HLA 11.1.2), 버전 관리. 비밀값 6개 내외 월 약 3달러 |
| EXT-08 | Amazon RDS for PostgreSQL | Aurora Serverless v2, Supabase(프로토타입) | 시범 운영 규모에 db.t4g.micro 단일 AZ로 충분(월 약 22달러), 시점 복구 7일(NFR-06). 행 잠금 트랜잭션 필요 |
| EXT-09 | API Gateway REST API + Lambda 인가자 + WAF | ALB + Ingress, HTTP API | REST API 단계에 WAF 직접 연결 가능(ADR-004, HTTP API는 WAF 연결 불가). 요청 제한 카운터를 WAF가 보관해 Redis 불필요 |
| EXT-10 | ECR · EKS · GitHub Actions OIDC | ECS Fargate, Docker Hub | 팀 배포 표준(`/npd:deploy` · `/npd:cicd`, ArgoCD · CronJob)과 일치(ADR-003 · ADR-013). OIDC로 장기 키 저장 없음. ECS는 월 약 80달러 저렴하나 표준 불일치(HLA 7.2.5) |
| EXT-11 | Route 53 + ACM + SNS 이메일 | 국내 도메인 등록 업체 + 외부 DNS, Slack 알림 | ACM 인증서 무료 · 자동 갱신, Route 53 상태 확인으로 가용성 99.0% 측정(HLA 8.4.2). 알림은 이메일로 충분(시범 운영 규모) |
| X-01 | (v0.1 해당 없음) Anthropic Claude API | Amazon Bedrock, OpenAI, Google Gemini | `ai-service-design.md` 2장 1순위 모델 그대로. 도입 시점에 같은 평가셋으로 재비교 |

- 가정: 실제 도메인 이름 · 도메인 구입처는 개발 단계에서 정함(HLA 7.2.2). 구입 비용(연 수만 원 수준)은 HLA 7.2.5에 없으므로  
  비용 표 갱신 대상 [아키 판단]

---

## 5. 실패 시 동작

| ID | 타임아웃 | 폴백 | 관련 시퀀스 |
|----|---------|------|------------|
| EXT-01 | 2초, 시간 초과 · 연결 실패 · 5xx만 재시도 1회 | 토큰 교환 실패 → 503 `KAKAO_UNAVAILABLE`, "다시 시도" 안내. 카카오 4xx → `INVALID_AUTH_CODE`. 닉네임 없음 → `NICKNAME_CONSENT_REQUIRED`. 연결 끊기 실패 → 경고 로그만, 탈퇴는 완료 | outer 01 · 10, inner `member-카카오로그인`, `member-회원탈퇴` |
| EXT-02 | SDK 기본 | 공유 실패 · SDK 미로드 → 링크 복사 · 기본 공유 창 · 대신 알릴 친구 통로. 로그인 인가 거부 → "카카오 로그인이 필요해요" + 다시 시도 | outer 01 · 04 · 09 |
| EXT-03 | SDK 기본 (권장 2초, 개발 단계 확정) | 장애 → `FundingError(SAVE_FAILED)` 503, 트랜잭션 롤백. 평문을 다른 곳에 임시 저장하지 않음 | inner `funding-받을곳저장`, `funding-받을곳조회`, `funding.puml` KeyCipherPort |
| EXT-04 | 5초, SDK 재시도 1회 | 업로드 실패 → 오류 응답, 사용자 재시도(쇼핑몰 주소로도 선물 등록 가능). 삭제 실패 → 메타를 남겨 다음 주기(5분)에 다시 시도 | inner `share-사진올리기`, `share-사진정리` |
| EXT-05 | 무효화 5초, 재시도 1회 | 실패 → 경고 로그만. 원본은 이미 삭제되어 CDN 캐시 만료(사진 최대 1일) 뒤 사라짐 | inner `share-사진정리` |
| EXT-06 | SDK 기본, 캐시 `POLICY_CACHE_SECONDS` | 장애 → 마지막 캐시 값 사용, 캐시도 없으면 503 `SAVE_FAILED`(funding). share 문구 읽기 실패 → funding과 같이 마지막 캐시 값, 캐시도 없으면 503 | `funding.puml` PolicyConfigPort, `share.puml` ContentSettingsPort |
| EXT-07 | 기동 시 1회 주입 | 주입 실패 → Pod 준비 점검 실패, 이전 Pod 유지(Rolling Update `maxUnavailable: 0`) | HLA 10.1.2 · 10.2.1 |
| EXT-08 | 연결 풀 기본 | 커밋 실패 → 503(`SAVE_FAILED`), 클라이언트 재시도. 장애 시 시점 복구(목표 4시간) | outer 05, HLA 7.2.4 |
| EXT-09 | 인가자 3초, 인가 결과 캐시 300초 | 인가 실패 → 401. 요청 비율 초과 → 429 `TOO_MANY_REQUESTS` | HLA 7.2.1 · 7.2.3 · 8.1.1 |
| EXT-10 | 해당 없음 (배포 시점) | 배포 실패 → ArgoCD 이전 커밋으로 되돌림 | HLA 10.1.2 |
| EXT-11 | 상태 확인 기본 주기 | 알림 실패 시 CloudWatch 대시보드로 확인(운영자 일일 점검) | HLA 8.4.2 |

- 검토 필요: EXT-03 KMS 호출 시간 제한 값은 시퀀스에 없음. 개발 단계에서 boto3 설정(`connect_timeout` · `read_timeout`)으로  
  정하고 시퀀스 note에 반영 권장  
- 확정(2026-12-11, 데브-백 재리뷰): `share` 문구 설정은 SSM Parameter Store(`ParameterStoreContentSettings`),  
  로컬 · CI는 파일 구현체(`FileContentSettings`). 포트(`ContentSettingsPort`)는 그대로

---

## 6. 시퀀스 참여자 대조 (검증 프로토콜 7번)

- 방법: `docs/design/sequence/**/*.puml` 36개에서 `participant` · `database` · `actor` 선언을 스크립트로 추출 →  
  `(E)` 표시 참여자와 외부 연동 어댑터(Port 구현체)를 이 문서 ID와 1:1 대응  
- 결과: 외부 참여자 누락 0건, 어댑터 누락 0건

### 6.1 외부 참여자 → ID

| 시퀀스 참여자 | 등장 파일 | 대응 ID | 비고 |
|--------------|----------|--------|------|
| 카카오 로그인(E) | outer 01, inner `member-카카오로그인` · `member-회원탈퇴` | EXT-01 | |
| 카카오톡 공유 SDK(E) | outer 04 · 09 | EXT-02 | |
| 친구의 송금 앱(E) | outer 05 | N-01 | 크리덴셜 없음 |
| 링크 미리보기 수집기(E) | outer 04, inner `share-초대미리보기응답` | N-02 (+ EXT-05 판별) | 크리덴셜 없음 |
| 키 관리 / 키 관리(E) | inner `funding-받을곳저장` · `funding-받을곳조회` | EXT-03 | |
| 객체 저장소(E) | inner `share-사진올리기` · `share-사진정리` | EXT-04 | |
| 객체 저장소 / CDN | outer 02 · 09 · 10 | EXT-04 + EXT-05 | |
| CDN(E) | inner `share-사진정리` | EXT-05 | |
| API Gateway / API Gateway(E) | outer · inner 다수 | EXT-09 | |
| 관계형 DB funding 스키마(E), member 스키마(PostgreSQL)(E), share 스키마(PostgreSQL)(E) | inner 다수 | EXT-08 | 로컬은 docker-compose |
| 주기 작업 트리거 / 주기 작업 트리거(E) | outer 06 · 08 · 10, inner 마감 · 정리 4개 | 내부 (Kubernetes CronJob) | 크리덴셜은 `INTERNAL_TOKEN`(3.2, EXT-07) |
| 운영 내부 경로(E) | inner `funding-펀딩멈춤` | 내부 (IAM + `kubectl`) | 운영자 IAM은 EXT-10 |
| funding(E) · member 서비스(E) · share 서비스(E) | inner 서비스 간 호출 | 제외 (내부 서비스 S1 · S2) | `INTERNAL_TOKEN` |

### 6.2 외부 연동 어댑터 → ID

| 포트(어댑터) | 서비스 | 대응 ID |
|-------------|--------|--------|
| KakaoAuthPort (KakaoOAuthGateway) | member | EXT-01 |
| TokenIssuerPort (JwtTokenIssuer) | member | EXT-07 (`JWT_SIGNING_KEY`) |
| KeyCipherPort (KeyManagementCipher) | funding | EXT-03 |
| PolicyConfigPort (ConfigStorePolicyConfig) | funding | EXT-06 |
| EditTokenPort (HmacEditTokenSigner) | funding | EXT-07 (`EDIT_TOKEN_SECRET`) |
| PhotoStoragePort (S3PhotoStorage) | share | EXT-04 |
| CdnInvalidationPort (CloudFrontInvalidator) | share | EXT-05 |
| ContentSettingsPort (ParameterStoreContentSettings) | share | EXT-06 |
| 내부 Repository · UnitOfWork 어댑터(Sql* · Postgres*) | 전 서비스 | EXT-08 |
| ClockPort · TokenGeneratorPort · ImageProcessorPort(Pillow) | 각 서비스 | 해당 없음 (프로세스 내부) |

---

## 7. `/npd:develop` Phase 0 준비 순서 (권장)

1. 카카오 개발자 앱 2개(운영 · 테스트) 생성 → EXT-01 · EXT-02 키 4종 발급, Redirect URI · Web 도메인 등록  
2. 3.2 비밀값 4종 생성(환경별 다른 값). ADR-015(JWT 서명 방식) 확정 후 키 형식 결정  
3. 로컬 개발은 카카오 테스트 앱 키 + 3.2 비밀값만으로 시작 가능. AWS 연동(EXT-03 ~ EXT-06)은 가짜 구현 또는  
   LocalStack · MinIO로 대체  
4. AWS 계정 · GitHub OIDC 역할(EXT-10) 준비 후 EXT-03 ~ EXT-09 생성, 시범 운영 전 EXT-11 준비
