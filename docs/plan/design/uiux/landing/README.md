# 랜딩 페이지 (생일 선물 펀딩, 가칭)

## 주소
- 공개 주소: https://bday-gift-landing.netlify.app  
- Netlify 관리 화면: https://app.netlify.com/projects/bday-gift-landing  
- Netlify 사이트 ID: `ca42a4ba-1073-4f39-bd95-9eda4dd53467`  
- 원본 시안(Claude 아티팩트): https://claude.ai/artifact/6tjJGQgkBGmHfihSs5zz2U  

## 폴더 구성
| 파일 | 설명 |
|------|------|
| `landing.html` | 랜딩 페이지 본문 |
| `images/` | 페이지 그림 5장 (webp) |
| `supabase-config.js` | Supabase(온라인 데이터 저장소) 연결 정보와 프로토타입 주소 |
| `_redirects` | 첫 주소(`/`)로 들어오면 `landing.html`을 보여 주는 Netlify 설정 |

## Supabase로 모으는 것
- 시범 운영 소식 받기 신청: 이메일 주소 (`landing_signups` 표)  
- 방문과 버튼 누름 기록: 개인정보 없음 (`landing_events` 표)  
  - `page_view`: 방문, `cta_click`: 시작 버튼 누름(어느 버튼인지 함께 저장), `signup`: 신청 완료  
- 시작 버튼 4곳은 프로토타입 주소로 이동함 (`supabase-config.js`의 `prototypeUrl`)  
- 저장 구조와 보안 규칙: `supabase/migrations/20261211000000_landing_prototype.sql`  
- 모인 데이터 보기: Supabase SQL 편집기  
  (https://supabase.com/dashboard/project/pphuadkcuneildxymlcc/sql/new) 에서 아래 실행  

```sql
select * from landing_signups order by created_at desc;
select event, label, count(*) from landing_events group by 1, 2 order by 3 desc;
```

## 변경 시 재배포 방법
1. 이 폴더의 `landing.html`, `images/` 등을 고침  
2. 브라우저로 `landing.html`을 열어 바뀐 내용 확인  
3. 작업 폴더(workspace)에서 PowerShell로 아래 명령 실행  

```powershell
npx.cmd -y netlify-cli deploy --prod --dir "docs/plan/design/uiux/landing" --site ca42a4ba-1073-4f39-bd95-9eda4dd53467 --no-build
```

4. 명령 끝에 나오는 `Production URL`을 열어 바뀐 내용 확인  

### 참고
- `npx` 대신 `npx.cmd`를 씀: 이 PC는 PowerShell 스크립트 실행이 막혀 있어 `npx`가 오류를 냄  
- Netlify 로그인이 풀렸으면 먼저 `npx.cmd -y netlify-cli login` 실행 후 브라우저에서 승인  
- 새 사이트는 Netlify가 기본으로 "방문자 로그인 보호"를 켬. 이 사이트는 2026-12-11에 꺼 두었음  
  (다시 켜지면 관리 화면 → Project configuration → Access & security → Visitor access 에서 끔)  
- `supabase-config.js`의 anonKey는 공개용 키라 브라우저에 보여도 됨.  
  표는 직접 읽고 쓸 수 없고 정해진 함수로만 드나들게 막아 두었음.  
  service_role 키(관리자 키)는 이 폴더에 절대 넣지 않음
