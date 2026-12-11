## 재리뷰 판정 (파이프) — high-level-architecture v0.2

### 높음 3건
- [해소] 노드 용량(7.2.1.1 · 7.2.5): 네임스페이스별 요청 합계표(3.20 vCPU · 7.75Gi) 추가, c6g.large 3대(메모리 약 78%),  
  사용자 정의 NodePool로 계열 고정, 개발 복제 1개 · 업무 시간 밖 0개, 비용 411달러로 재계산함. t4g 가정 폐기 확인
- [해소] IaC 미정(10.3 · ADR-018): Terraform 1개 고정, 범위에 VPC · EKS · RDS · API Gateway · WAF · Lambda 인가자 ·  
  CloudFront Function · KMS · 경보 · ArgoCD 설치까지 포함, `plan` PR · `apply` 승인 뒤 GitHub Actions, 재구축 시험(12.4) 있음
- [해소] CronJob 실패 감지(10.2.1.1): `job_completed` 15분 무성공 경보(데이터 없음도 경보), `set -e` 금지 부분 실패 계속,  
  `activeDeadlineSeconds: 240` · `startingDeadlineSeconds: 120` · 이력 3/5 · ECR 고정 이미지 명시, 30분 중지 장애 시험 포함

### 남은 지적 (판정에 영향 없음, `/npd:deploy` 단계에서 처리)
- [낮음] 호출 5개 × `--max-time 50` = 최악 250초 > `activeDeadlineSeconds` 240초. 마지막 호출이 잘릴 수 있음 →  
  `--max-time 40`으로 낮추거나 전체 상한 270초 이하로 맞춤 (다음 주기 시작 300초 전 종료는 유지)
- [낮음] 7.2.1.1 메모리 78%는 "할당 가능량 3.3GiB 가정" 기준. 실제 Auto Mode 노드 할당 가능량을 첫 배포 뒤 실측해 표 갱신

### 예산 권고 (ADR-003, 피오 판단용)
- 월 상한 70만 원 이상(411달러 + 경보 여유 20%)이면 EKS 유지, 그 아래면 ECS Fargate 전환.  
  전환은 1 ~ 2주 비용이 커지기 전, 준비 단계(2026-12) 안에 결정해야 함 — 스프린트 1 이후엔 매니페스트 · CD 재작업이 늘어남

### 최종 판정
- **승인** (높음 3건 모두 해소. EKS/ECS 선택은 설계 결함이 아닌 예산 판단으로 D 항목 유지)
