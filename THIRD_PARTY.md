# 제3자 구성 요소

| 이름 | 버전 또는 확인 위치 | 라이선스 | 출처 |
|---|---|---|---|
| Terraform CLI | `terraform version`으로 기록, 코드 조건 1.4 이상 2.0 미만 | 배포 버전에 따라 MPL-2.0 또는 BUSL-1.1 | https://developer.hashicorp.com/terraform |
| CloudStack Terraform Provider | 0.5.x, init 후 lock 파일 확인 | Apache-2.0 | https://registry.terraform.io/providers/cloudstack/cloudstack |
| Docker Engine | Ubuntu 패키지 `docker.io`, 배포 후 확인 | Apache-2.0 | https://github.com/moby/moby |
| Python | 앱 이미지 3.12 계열, VM은 Ubuntu 기본 Python 3 | PSF-2.0 | https://www.python.org/ |
| Python Official Image | `python:3.12-slim-bookworm`, 배포 후 이미지 ID 기록 | 이미지 레시피 및 구성 패키지별 라이선스 | https://hub.docker.com/_/python |
| SQLite | Python 런타임의 `sqlite3.sqlite_version`에서 확인 | 퍼블릭 도메인 | https://sqlite.org/copyright.html |
| NGINX Open Source | Ubuntu 패키지, `nginx -v`로 확인 | BSD-2-Clause | https://github.com/nginx/nginx |
| Prometheus와 Node Exporter | Ubuntu 패키지, 배포 후 확인 | Apache-2.0 | https://prometheus.io/ |
| k6 | 사용자 환경의 `k6 version`으로 확인 | AGPL-3.0 | https://github.com/grafana/k6 |
| TFLint | 사용자 환경의 `tflint --version`으로 확인 | MPL-2.0 | https://github.com/terraform-linters/tflint |
| UFW | Ubuntu 패키지, 배포 후 확인 | GPL-3.0 | https://launchpad.net/ufw |
| OpenSSL | Ubuntu 패키지, `openssl version`으로 확인 | Apache-2.0 (3.x) | https://openssl-library.org/ |
