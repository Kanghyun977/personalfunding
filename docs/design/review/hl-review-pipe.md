## 리뷰 의견 (파이프)
### 조건부 승인
- EKS 유지 권고(조건부). 근거: `/npd:deploy` · `/npd:cicd` 자동화 표준(Kustomize · ArgoCD · CronJob)을 그대로 재사용,  
  ECS 전환 시 배포 가이드 · 주기 작업 트리거 재작성 비용이 월 약 80달러(6개월 약 67만 원) 절감보다 큼, `ai` 확장 수용  
- 조건: 아래 [높음] 3건 반영 + 비용 재계산. 재계산 합계가 시범 운영 예산을 넘으면 ADR-003 기준대로 ECS Fargate 전환

### 긍정적 평가
- 서비스 3개 · RDS 1개 · Redis 없음 · 브로커 없음으로 구성요소 수를 시범 운영 규모에 맞게 최소화함
- ADR-014(NAT 1개를 RDS와 같은 AZ)의 근거가 명확함. 99.0%(월 약 7.3시간 허용)와 RTO 4시간이 정합함
- GitHub Actions OIDC(장기 키 없음), git-sha 태그, 경로별 빌드, 앞뒤 호환 DB 변경으로 앱만 롤백하는 정책이 적절함
- `/internal/**`을 API Gateway에 만들지 않아 외부 노출을 구조적으로 차단함. 개발 · 운영의 RDS · 비밀값 · KMS 분리
- 시범 운영 전 시점 복구 연습 1회와 소요 시간 기록을 계획함

### 개선 필요 사항
- [높음] 7.2.1 · 7.2.5: 노드 2개 용량 부족 예상. 운영 Pod 요청 합 1.2 vCPU · 3Gi + 개발 네임스페이스 동일 규모 + 개발용  
  PostgreSQL + ArgoCD(약 1Gi) + 관측 애드온 + 롤링 시 maxSurge 여유를 더하면 4GiB 노드 2개를 넘김 → Auto Mode가 3번째 노드를  
  띄워 비용표와 어긋남. 또한 Auto Mode 기본 NodePool은 c · m · r 계열만 써서 t4g 상당 가정이 맞지 않을 수 있음.  
  대안: 개발 Pod 복제 1개 · 업무 시간 외 0개(CronJob으로 자동 축소), 사용자 정의 NodePool로 인스턴스 계열 고정,  
  요청 합계표(네임스페이스별) 추가 후 비용 재계산
- [높음] 10.1 · 7.2.4: 인프라 코드화(IaC) 도구 미정. "Git으로 재구축"이 매니페스트에만 해당하고 VPC · EKS · RDS · API Gateway ·  
  WAF · Lambda 인가자 · CloudFront Function · KMS는 수동 생성이 됨 → 수동 배포 금지 원칙 위반, RTO 4시간 재구축 근거 없음.  
  대안: Terraform(또는 CDK) 1개로 고정, `plan`은 PR, `apply`는 승인 후 GitHub Actions. 인가자 · CloudFront Function 배포도 포함
- [높음] 10.2.1 주기 작업: 단일 트리거 CronJob의 실패 감지 없음. "재시도 안 함"이라 연속 실패 시 펀딩 종료 · 수취정보 파기  
  (NFR-08 · 09)가 조용히 멈춤. 대안: 마지막 성공 시각 지표 + 15분(3주기) 무성공 경보, 호출 5개 중 하나 실패해도 나머지 계속  
  (`set -e` 금지, 종료 코드만 실패 집계), `activeDeadlineSeconds` · `startingDeadlineSeconds` · 이력 보관 수 명시, 이미지는 ECR 고정
- [중간] 7.2.3: `/internal` 보호가 NetworkPolicy 하나뿐. Auto Mode에서 NetworkPolicy는 별도 활성화 설정이 필요함.  
  운영자 멈춤(pause) 같은 위험 경로라 서비스 계정 토큰 또는 내부 공유 토큰 검증을 한 겹 더 둠
- [중간] 10.2.1 비밀값: "Secrets Store CSI Driver 또는 External Secrets" 미확정. 앱이 이미 Parameter Store · KMS를 SDK로 읽으므로  
  Pod Identity + SDK로 Secrets Manager를 직접 읽어 추가 구성요소 0개로 줄이기를 권고. 비밀값 교체 절차(재기동 자동화) 명시
- [중간] 10.1.2: 개발 → 운영 승격 흐름 없음. 같은 이미지(git-sha)를 `overlays/prod`로 올리는 PR + GitHub Environments 승인  
  1단계, 배포 후 상태 점검 실패 시 자동 되돌림 기준 명시. DB 변경 Job은 ArgoCD PreSync 훅으로 순서 고정
- [중간] 10.1.2 웹 앱 롤백: "이전 빌드를 다시 올림"은 수동. S3에 git-sha 접두어로 빌드 보관 → 배포 = `index.html` 교체 +  
  무효화, 롤백 = 이전 sha 재실행(워크플로 입력값)으로 자동화
- [중간] 7.2.5: 비용표 누락 — CloudWatch Container Insights(지표 · 로그 수집량 따라 월 수십 달러 가능), 노드 EBS, AZ 간 전송.  
  EKS 표준 지원 종료 후 연장 지원은 클러스터 비용이 크게 오르므로 버전 올림 주기(연 1 ~ 2회)를 운영 계획에 넣음
- [낮음] 10.2.2: 팀 배포 가이드 예제는 NGINX Ingress 기준, 이 문서는 NLB + TargetGroupBinding. `/npd:deploy` 단계에서 차이 명시
- [낮음] 10.1.1: ARM64 이미지는 QEMU 대신 ARM 실행기로 빌드(시간 단축), ECR 태그 변경 불가 설정 · 수명 주기 정책 추가

### 질문 사항
- 시범 운영 월 예산 상한이 정해졌는지 (ADR-003 전환 기준 30만 원과 재계산 결과 비교 필요)
- Auto Mode 내장 로드밸런서 기능으로 TargetGroupBinding을 쓰는지, AWS Load Balancer Controller를 따로 설치하는지
- ArgoCD를 클러스터 안에 직접 설치할지, EKS 관리형 Argo CD 기능을 쓸지 (노드 용량 · 운영 부담 차이)
- 개발 환경 PostgreSQL 컨테이너의 데이터가 노드 교체(Auto Mode 최대 수명 주기) 때 사라져도 되는지
