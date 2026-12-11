# 캠퍼스 열람실 좌석 안내

시험 기간에 학생이 가상 열람실의 남은 좌석을 조회하는 서비스다. 앱 한 대가 멈춰도 조회를 유지하는 가용성을 첫 번째 목표로, 부하 증가에 대응하는 성능을 두 번째 목표로 삼았다.

![Solid Cloud 실습 아키텍처](docs/figures/architecture.png)

| 계층 | 배포 구성 |
|---|---|
| 진입점 | Nginx HTTPS·부하 분산·캐시, Prometheus를 실행하는 VM 1대 |
| 애플리케이션 | Docker 컨테이너를 실행하는 별도 VM 2대 |
| 데이터 | SQLite 원본, 내부 조회 API와 백업을 운영하는 VM 1대 |
| 접근 제어 | 학교 VPN, UFW 및 SSH 키 인증 |

## 주요 실습 결과

| 항목 | 결과 |
|---|---|
| 앱 장애 시험 | 앱 1대에서 성공률 80.0%, 관측 중단 40.86초. 앱 2대에서 237건 모두 성공 |
| 최초 부하 시험 | 100 RPS 조건에서 p95 56.8ms → 20.8ms, 캐시 적중률 99.7% |
| 12월 11일 추가 부하 시험 | 실제 99.9 RPS에서 p95 45.17ms → 37.54ms, 데이터 VM 평균 CPU 17.42% → 4.04% |
| 백업·복원 | 사용자 API가 503에서 200으로 돌아오기까지 59초. 외부 백업 저장 시각과 사고 사이 약 16분 55초 |
| Terraform 재생성 | 기존 VM 삭제와 새 VM 배포 뒤 `/healthz` HTTP 200 확인 |
| Prometheus | 앱 수집 대상 2/2, 노드 수집 대상 4/4 모두 UP |

## 제출용 GitHub 저장소

[CampusSeat 소스 코드 및 실습 자료](https://github.com/qwqwe45/campus-seat)

## 실행과 제출 자료

VPN에 연결하고 [배포·검증 절차](docs/RUNBOOK.md)를 따라 CloudStack 계정의 API 키와 SSH 공개 키를 설정한다. Terraform 구성과 입력 예시는 `terraform/`에 있다. `app/`, `config/`, `scripts/`, `tests/`에는 서비스, 운영 설정, 배포 및 검증 코드가 있다. 로컬 기능 확인은 저장소 루트에서 `python3 tests/smoke.py`를 실행한다.

- [보고서 PDF](docs/REPORT.pdf) · [보고서 Markdown](docs/REPORT.md)
- [S1 앱 장애](scenarios/S1.md) · [S2 부하 증가](scenarios/S2.md)
- [추가 부하 시험 결과](evidence/08c-rerun-cache-metrics.png)
- [실습 캡처 목록](evidence/README.md) · [AI 활용 기록](ai-log.md) · [제3자 도구 및 라이선스](THIRD_PARTY.md)
