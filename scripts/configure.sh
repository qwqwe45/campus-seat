#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
role=$1; self=$2; edge=$3; data=$4; operator=$5; service_cidr=$6; cache=$7
shift 7
apps=("$@")
cd /opt/campusseat
install -d -m 0755 /etc/campusseat

apt-get update -qq
apt-get install -y ufw curl

# The management rule is installed first. Each CloudStack VM belongs to this project.
ufw allow from "$operator" to any port 22 proto tcp
ufw default deny incoming
ufw default allow outgoing
ufw logging low

if [[ $role == edge ]]; then
    ufw allow from "$service_cidr" to "$self" port 443 proto tcp
    ufw allow from "$operator" to "$self" port 9090 proto tcp
elif [[ $role == data ]]; then
    for app in "${apps[@]}"; do ufw allow from "$app" to "$self" port 9000 proto tcp; done
    ufw allow from "$edge" to "$self" port 9100 proto tcp
else
    ufw allow from "$edge" to "$self" port 8000 proto tcp
    ufw allow from "$edge" to "$self" port 9100 proto tcp
fi
# Reconcile only rules managed for this lab after any replacement or scale change.
ufw --force enable
python3 scripts/firewall.py "$role" "$self" "$edge" "$operator" "$service_cidr" "${apps[@]}"
if [[ $role == edge ]]; then
    apt-get install -y nginx prometheus prometheus-node-exporter openssl
elif [[ $role == data ]]; then
    apt-get install -y prometheus-node-exporter
else
    apt-get install -y docker.io prometheus-node-exporter
fi
if [[ $role == edge ]]; then
    install -d -m 0755 /etc/systemd/system/prometheus-node-exporter.service.d
    printf '[Service]\nExecStart=\nExecStart=/usr/bin/prometheus-node-exporter --web.listen-address=127.0.0.1:9100\n'         > /etc/systemd/system/prometheus-node-exporter.service.d/campusseat.conf
    systemctl daemon-reload
    systemctl restart prometheus-node-exporter
fi
systemctl enable --now prometheus-node-exporter

if [[ $role == data ]]; then
    id -u campusseat >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin campusseat
    printf 'DATA_BIND=%s\n' "$self" > /etc/campusseat/data.env
    install -m 0644 config/seat-data.service config/seat-backup.service config/seat-backup.timer /etc/systemd/system/
    systemctl daemon-reload
    systemctl enable seat-data seat-backup.timer
    systemctl restart seat-data
    systemctl start seat-backup.timer
elif [[ $role == app-* ]]; then
    printf 'DATA_URL=http://%s:9000\nAPP_VERSION=1.0.0\nINSTANCE_NAME=%s\nAPP_BIND=%s\n' \
        "$data" "$role" "$self" > /etc/campusseat/app.env
    systemctl enable --now docker
    docker build --tag campusseat:1.0.0 app/
    install -m 0644 config/seat-app.service /etc/systemd/system/
    systemctl daemon-reload
    systemctl enable seat-app
    systemctl restart seat-app
else
    install -d -m 0700 /etc/nginx/campusseat
    if [[ ! -f /etc/nginx/campusseat/tls.key ]] || \
        ! openssl x509 -noout -checkip "$self" -in /etc/nginx/campusseat/tls.crt | grep -q 'does match'; then
        (umask 077
         openssl req -x509 -nodes -newkey rsa:3072 -days 30 \
             -subj '/CN=CampusSeat Lab' -addext "subjectAltName=IP:$self" \
             -keyout /etc/nginx/campusseat/tls.key -out /etc/nginx/campusseat/tls.crt)
    fi
    chmod 0644 /etc/nginx/campusseat/tls.crt
    install -d -o www-data -g www-data /var/cache/nginx/campusseat
    rm -f /etc/nginx/sites-enabled/default
    python3 scripts/render_edge.py "$cache" "$data" "${apps[@]}"
    nginx -t
    systemctl enable --now nginx
    systemctl reload nginx
    promtool check config /etc/prometheus/prometheus.yml
    systemctl enable prometheus
    systemctl restart prometheus
fi
