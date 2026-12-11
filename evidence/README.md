# 실습 증빙

제출용 캡처에서 터미널의 사용자명·컴퓨터 이름과 실제 사설 IP를 가렸다. 명령, 시각, 측정값은 원본 화면의 내용을 사용했다.

| 파일 | 증빙 내용 |
|---|---|
| [01-terraform-checks.png](01-terraform-checks.png) | Terraform fmt·validate, TFLint, VM 4대 정책 검사 통과 |
| [02a-terraform-destroy-plan.png](02a-terraform-destroy-plan.png) | 기존 VM 4대 삭제 계획 |
| [02b-terraform-recreate-plan.png](02b-terraform-recreate-plan.png) | VM 4대 생성 계획 |
| [02c-https-after-redeploy.png](02c-https-after-redeploy.png) | 재배포 뒤 새 인증서로 검증한 `/healthz` HTTP 200 응답과 UTC 시각 |
| [02d-terraform-destroy-applied.png](02d-terraform-destroy-applied.png) | Terraform 적용 결과 `4 destroyed` |
| [02e-terraform-recreated.png](02e-terraform-recreated.png) | Terraform 적용 결과 `4 added` |
| [03-access-check.png](03-access-check.png) | edge 443 접속 성공, app 8000·data 9000 직접 접속 실패 |
| [04a-s1-app-failover.png](04a-s1-app-failover.png) | 앱 1대·2대 구성의 요청 성공률과 지연 요약 |
| [04b-s1-interruption.png](04b-s1-interruption.png) | S1 관측 시간대와 기준선 중단 40.86초 |
| [05-s2-cache-load.png](05-s2-cache-load.png) | 10·30·100 RPS의 캐시 OFF·ON 비교 |
| [06a-backup.png](06a-backup.png) | 사고 전 백업 시각과 12,288바이트 크기 |
| [06b-data-incident.png](06b-data-incident.png) | 데이터 서비스 정지 시각과 HTTP 503 |
| [06c-data-restore.png](06c-data-restore.png) | 데이터 복원 뒤 좌석 API HTTP 200과 복원 확인 시각 |
| [07-prometheus-targets.png](07-prometheus-targets.png) | Prometheus 앱 2/2, 노드 4/4 수집 성공 |
| [08a-rerun-health.png](08a-rerun-health.png) | 12월 11일 추가 시험 전 재배포 환경에서 상태 조회 HTTP 200과 열람실 3개 확인 |
| [08b-rerun-prometheus.png](08b-rerun-prometheus.png) | 12월 11일 추가 시험 환경에서 앱 2/2, VM 4/4 수집 대상 UP 확인 |
| [08c-rerun-cache-metrics.png](08c-rerun-cache-metrics.png) | 12월 11일 100 RPS 추가 시험의 측정 시각, 실제 RPS, p95와 VM별 평균 CPU·메모리 |
| [local-smoke.txt](local-smoke.txt) | 로컬 앱 기능 시험 결과 |
