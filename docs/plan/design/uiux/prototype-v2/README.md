# 프로토타입 v2 (생일 선물 펀딩, 가칭)

## 주소
- 공개 주소: https://bday-gift-prototype.netlify.app (첫 화면 `00-로그인.html`로 이동)  
- Netlify 관리 화면: https://app.netlify.com/projects/bday-gift-prototype  
- Netlify 사이트 ID: `119cbb14-8326-4f2d-9c8d-59ecaf5f503b`  
- Supabase 프로젝트: `bday-gift-funding`  
  (https://supabase.com/dashboard/project/pphuadkcuneildxymlcc)  
- 원본 시안(Claude 아티팩트): https://claude.ai/artifact/HTV4DTjcykA8Krmnm9cyYM  

## 폴더 구성
| 파일 | 설명 |
|------|------|
| `00-로그인.html` ~ `20-상태안내.html` | 화면 21개 |
| `common.css`, `common.js` | 공통 모양과 공통 기능 (아티팩트 원본 그대로) |
| `proto-sync.js` | Supabase 연결 기능 (이번에 추가) |
| `supabase-config.js` | Supabase 연결 정보 |
| `images/` | 화면 그림 12장 |

## Supabase로 달라진 점
- 주인공이 펀딩을 열면(또는 아래 "시험용 상태 바꾸기"로 샘플 펀딩을 만들면) Supabase에 저장됨  
- `10-초대알리기` 화면의 "시연용 초대 링크"를 다른 휴대폰에서 열면 같은 펀딩이 보임  
- 친구가 "보냈어요"를 알리면 Supabase에 쌓이고, 주인공이 `11-내펀딩`을 다시 열면 반영됨  
- 친구 화면에는 친구별 별명·금액을 보내지 않음. 모인 정도(%)와 사람 수만 맞춰서 보냄  
- Supabase에 연결이 안 되면 예전처럼 한 브라우저 안에서만 동작함  
- 저장 구조와 보안 규칙: `supabase/migrations/20261211000000_landing_prototype.sql`  

### 시연 순서 (휴대폰 2대)
1. 주인공 휴대폰: 공개 주소 → 카카오로 시작하기 → 선물 올리기 ~ 펀딩 열기  
   (빠르게 보려면 화면 아래 "시험용 상태 바꾸기" → "진행 중 40%")  
2. `10-초대알리기`에서 "시연용 초대 링크"를 복사해 친구 휴대폰으로 보냄  
3. 친구 휴대폰: 링크 열기 → 보태기 → 보냈어요 알리기  
4. 주인공 휴대폰: `11-내펀딩` 다시 열기 → 친구 별명과 모인 정도가 늘어난 것 확인  

## 변경 시 재배포 방법
1. 이 폴더의 화면 파일을 고침  
2. 브라우저로 고친 화면을 열어 확인 (Supabase 연결 없이도 열림)  
3. 작업 폴더(workspace)에서 PowerShell로 아래 명령 실행  

```powershell
npx.cmd -y netlify-cli deploy --prod --dir "docs/plan/design/uiux/prototype-v2" --site 119cbb14-8326-4f2d-9c8d-59ecaf5f503b --no-build
```

4. 명령 끝에 나오는 `Production URL`을 열어 확인  

### Supabase 저장 구조를 바꿀 때
1. `supabase/migrations/` 에 새 SQL 파일을 만듦 (기존 파일은 고치지 않음)  
2. Supabase SQL 편집기(https://supabase.com/dashboard/project/pphuadkcuneildxymlcc/sql/new)에  
   새 파일 내용을 붙여 넣고 Run  
3. 화면 쪽 코드(`proto-sync.js`)도 함께 고쳤으면 위 재배포 명령 실행  

### 참고
- `npx` 대신 `npx.cmd`를 씀: 이 PC는 PowerShell 스크립트 실행이 막혀 있어 `npx`가 오류를 냄  
- Netlify 로그인이 풀렸으면 먼저 `npx.cmd -y netlify-cli login` 실행 후 브라우저에서 승인  
- 새 사이트는 Netlify가 기본으로 "방문자 로그인 보호"를 켬. 이 사이트는 2026-12-11에 꺼 두었음  
- 시연용이라 받을 곳(송금 앱 링크·계좌번호)이 초대 링크를 아는 사람에게 보임.  
  실제 계좌번호는 넣지 말고 가상의 값으로 시연함  
- service_role 키(관리자 키)는 이 폴더에 절대 넣지 않음
