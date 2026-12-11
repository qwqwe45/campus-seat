# Solid Cloud 구축과 측정 절차

아래 명령은 프로젝트 루트에서 Bash로 실행한다. Windows에서는 WSL의 Ubuntu 터미널을 사용할 수 있다. VPN은 Windows에서 연결하고, WSL에서 콘솔 API와 사설 VM 주소까지 경로가 있는지 확인한다. WSL에 VPN 경로가 전달되지 않으면 학교 접속 가이드에 따라 호스트에서 접속을 확인한 뒤 경로 문제를 먼저 해결한다. HashiCorp Terraform, TFLint, k6, Python 3, OpenSSH, curl을 실행 환경에 준비한다.

## 1. 내 계정으로 최초 배포

1. VPN에 접속한다. 콘솔 **Network → Guest Networks**에서 강의의 기본 **Shared Network** ID를 복사한다. 콘솔 프로필에서 API Key와 Secret Key를 발급한다. 계정 화면이나 자격 증명은 공유하지 않는다.
2. 기존 실습 자원과 기본 4대에 필요한 한도(4 vCPU·8 GiB)를 확인한다. S1을 기본 실험 순서대로 하면 첫 배포는 앱 한 대를 포함해 3대다.
3. 프로젝트 루트에서 예시 파일을 복사하고 `shared_network_id`를 입력한다. 다른 실습과 충돌하지 않는 이름을 쓴다. `app_count = 1`로 시작하면 S1 기준선을 만들 수 있다.

```bash
ssh-keygen -t ed25519 -f ~/.ssh/campusseat_ed25519 -C campus-seat-lab
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
chmod 600 terraform/terraform.tfvars
read -rsp 'CloudStack API Key: ' TF_VAR_api_key; printf '\n'
read -rsp 'CloudStack Secret Key: ' TF_VAR_secret_key; printf '\n'
export TF_VAR_api_key TF_VAR_secret_key
```

개인 키에 암호를 걸었다면 Bash에서 `eval "$(ssh-agent -s)"` 후 `ssh-add ~/.ssh/campusseat_ed25519`를 실행한다. 자동화 SSH가 새 VM의 호스트 키를 등록한다. 재생성 뒤 동일 주소의 호스트 키가 바뀌면 콘솔에서 내 VM의 주소와 지문을 확인한 후 해당 주소의 이전 키를 교체한다.

```bash
mkdir -p .work
terraform -chdir=terraform init
terraform -chdir=terraform fmt -check
terraform -chdir=terraform validate
(cd terraform && tflint --init && tflint)
terraform -chdir=terraform plan -out=../.work/deploy.tfplan
terraform -chdir=terraform show -json ../.work/deploy.tfplan | python3 tests/policy.py
terraform -chdir=terraform apply ../.work/deploy.tfplan
python3 scripts/lab.py deploy --cache off
python3 scripts/lab.py cert .work/edge.crt
EDGE="$(terraform -chdir=terraform output -json hosts | python3 -c 'import json,sys; print(json.load(sys.stdin)["edge"])')"
BASE_URL="https://$EDGE"
curl --cacert .work/edge.crt "$BASE_URL/healthz"
curl --cacert .work/edge.crt "$BASE_URL/api/rooms"
```

`lab.py`가 Terraform VM 목록을 읽고 SSH로 앱·프록시·모니터링·호스트 방화벽을 구성한다. 기본 접속 허용 출처는 VM에서 관측한 현재 접속자 주소다. VPN 재연결 후 주소가 바뀌면 기존 VM의 관리 SSH가 차단될 수 있다. 변경 전 기록과 본인 VM 여부를 확인한 뒤 콘솔의 VM 화면에서 기존 관리 규칙을 수정하거나 실습 VM을 재생성한다. 이 구성은 VPN 환경용 자체 서명 인증서를 쓴다. 테스트에서 인증서를 명시해 검증한다. 브라우저에서 보고 싶다면 해당 실습 인증서를 별도로 신뢰한 뒤 접속한다.

CloudStack 포트 링크나 사용자 화면의 IP는 제출용 캡처에서 가린다. 역할 IP 확인은 로컬 `terraform -chdir=terraform output -json hosts`로 한다.

## 2. S1 기준선과 개선 후 시험

`app_count = 1`, 캐시 OFF에서 시작한다. `tests/probe.py`를 1번 터미널에서 실행한다. 2번 터미널에서 **본인 app-01 VM의** `seat-app`만 30초 멈췄다가 다시 시작한다. 데이터 VM과 로드밸런서는 유지한다. 기록에는 UTC 발생·감지·완화·복구 시각을 남긴다.

```bash
python3 tests/probe.py "$BASE_URL" .work/edge.crt .work/s1-before.csv --duration 120 --interval 0.5
```

별도 터미널에서 주소를 Terraform 출력으로 확인한 뒤 아래에서 `APP01`을 그 주소로 설정한다.

```bash
ssh -i ~/.ssh/campusseat_ed25519 "ubuntu@$APP01" \
  'date -u +%FT%TZ; sudo systemctl stop seat-app; sleep 30; sudo systemctl start seat-app; date -u +%FT%TZ'
```

`app_count = 2`로 설정하고 배포 절차의 plan·정책 검사·apply·deploy를 다시 수행한다. 캐시 OFF, 같은 VM 역할, 같은 30초 중단과 같은 프로브 설정으로 `s1-after.csv`를 만든다. 프로브 시각의 첫 실패부터 정상 응답 5회 연속의 첫 정상 시각까지를 관측 중단 시간으로 기록한다. 실패가 없었다면 관측 주기 0.5초의 표본에서 실패 0건으로 보고한다. Prometheus `/alerts`에서 앱 스크레이프 장애를 캡처하고, Nginx 로그에서 먼저 실패한 백엔드를 확인한다.

```bash
python3 tests/summarize.py .work/s1-before.csv
python3 tests/summarize.py .work/s1-after.csv
```

## 3. S2 성장과 SLO

앱 2대를 유지하고 캐시 OFF에서 10·30·100 RPS를 각각 60초 실행한다. 10 RPS를 피크 기준선, 100 RPS를 성장 시점의 시험 부하로 둔다. 각 단계 사이에 서버·부하 생성기가 안정되는지를 확인한다. 아래에서 캐시 ON으로 바꾼 뒤 같은 조건을 반복한다. 키·데이터·VM 유형과 측정 시간을 같게 두고 결과가 흔들리면 3회 반복한다. `dropped_iterations`가 생기면 목표 수치와 실제 처리량을 같이 적는다.

```bash
for rate in 10 30 100; do
  SSL_CERT_FILE="$PWD/.work/edge.crt" BASE_URL="$BASE_URL" TARGET_RPS="$rate" \
    RUN_TAG="cache-off-$rate" k6 run --quiet --no-color tests/load.js > ".work/s2-off-$rate.json"
done
python3 scripts/lab.py deploy --edge-only --cache on
for rate in 10 30 100; do
  SSL_CERT_FILE="$PWD/.work/edge.crt" BASE_URL="$BASE_URL" TARGET_RPS="$rate" \
    RUN_TAG="cache-on-$rate" k6 run --quiet --no-color tests/load.js > ".work/s2-on-$rate.json"
done
```

Prometheus `http://<edge>:9090/graph` 참고 쿼리. 실제 사용한 시각 구간을 맞춘다.

- 정상 요청과 503의 백엔드 요청률: `sum by (status)(rate(campus_app_requests_total{route="rooms"}[1m]))`
- 노드 CPU 사용률: `100 * (1 - avg by (instance)(rate(node_cpu_seconds_total{mode="idle"}[1m])))`
- 메모리 사용률: `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)`
- 구성 요소 관측 상태: `up{job=~"campus_apps|campus_nodes"}`

k6의 실제 요청률·성공 요청 p95(`campus_success_duration`)·성공 비율(`campus_success`)·캐시 히트율(`campus_cache_hit`), Prometheus의 CPU·메모리를 표에 적는다. 필요할 때만 `app_count = 3`을 비교한다. SLO는 k6가 본 사용자 요청 결과로 판정한다. 월간 SLO의 목표값과 단기 시험 창의 결과는 관측 기간을 명시한다.

## 4. 백업과 복구

복구 검증 중에는 캐시를 OFF로 설정한다. 데이터 VM에서 관리자가 쓰기 테스트를 수행한다. 아래의 열람실·점유 수는 샘플 값이다.

1. `python3 scripts/lab.py backup .work/preincident.sqlite3`로 새 스냅샷을 내려받고 UTC 시각과 값을 기록한다. 로컬 파일은 VM과 다른 위치의 사본이다.
2. 본인 데이터 VM에서 `sudo -u campusseat python3 /opt/campusseat/app/service.py update '라온 열람실' 31` 을 실행한다. API에서 변경을 확인한다.
3. 사고 시각 T0를 기록하고 데이터 서비스만 중단한다. 실습 재현은 `sudo systemctl stop seat-data.service`로 한다. 조회 API가 HTTP 503을 반환하는지 확인한다.
4. `python3 scripts/lab.py restore .work/preincident.sqlite3`로 복원한다. 복원 스크립트는 기존 DB를 데이터 VM 내부에 별도로 보관한다. 사용자 경로에서 정상 조회와 마지막 복원된 값을 확인한 시각을 T1로 기록한다.
5. T0와 백업 시각의 차이, T1과 T0의 차이, 되돌아간 테스트 갱신 건수를 기록한다. 이번 시험 대상은 DB 서비스 중단과 백업 복원이다. VM 전체 손실을 시험했다면 재생성과 재설정 시간까지 별도로 기록한다.

## 5. 재현성·보안·정리

- 제출할 요약 로그의 IP와 계정 정보를 가린다. TFLint 결과, 수정 내역, Terraform plan과 정책 검사 통과 출력, 인증서 검증, ACL 접근 성공·거부의 증빙을 확보한다.
- 자기 환경에서 VPN → edge:443은 성공하고 VPN → app:8000 / data:9000은 거부되는지 확인한다. 구성 파일 밖의 학교 서비스나 다른 VM에는 작업하지 않는다.
- state, 실제 tfvars, plan 원본, UFW 로그 원본, 키, 테스트 DB를 제출하지 않는다. 운영자 SSH와 API 자격 증명을 본인 PC에 보관한다.
- 재생성 시험 전 DB 스냅샷·증빙을 PC로 복사한다. 이 프로젝트 전용 state에 등록된 VM이 맞는지 `terraform state list`와 `plan -destroy`로 확인한다. `destroy → apply → lab.py deploy → curl`의 성공과 시간을 기록한다. 재생성으로 주소가 바뀌면 인증서를 새 파일로 받아 사용한다.
- 최종 캡처를 보관한 뒤 이 프로젝트 VM을 정리하고, 현재 셸에서 `unset TF_VAR_api_key TF_VAR_secret_key`를 실행한다.
