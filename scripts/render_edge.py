"""Render the ingress and metrics target lists from Terraform outputs."""
import json
from pathlib import Path
import sys

cache, data, *apps = sys.argv[1:]
source = Path("config/nginx.conf.tmpl").read_text()
upstreams = "\n".join(f"    server {ip}:8000 max_fails=1 fail_timeout=5s;" for ip in apps)
cache_lines = """        proxy_cache campus_rooms;
        proxy_cache_valid 200 5s;
        proxy_cache_lock on;""" if cache == "on" else "        proxy_cache off;"
nginx = source.replace("@UPSTREAM@", upstreams).replace("@CACHE@", cache_lines)
Path("/etc/nginx/conf.d/campusseat.conf").write_text(nginx)

config = {
    "global": {"scrape_interval": "5s", "evaluation_interval": "5s"},
    "rule_files": ["/etc/prometheus/campusseat-alerts.yml"],
    "scrape_configs": [
        {"job_name": "campus_apps", "static_configs": [{"targets": [f"{ip}:8000" for ip in apps]}]},
        {"job_name": "campus_nodes", "static_configs": [
            {"targets": [f"{ip}:9100" for ip in [*apps, data, "127.0.0.1"]]}
        ]},
    ],
}
Path("/etc/prometheus/prometheus.yml").write_text(json.dumps(config, indent=2) + "\n")
Path("/etc/prometheus/campusseat-alerts.yml").write_text("""groups:
  - name: campus
    rules:
      - alert: CampusAppScrapeDown
        expr: up{job="campus_apps"} == 0
        for: 15s
        labels:
          severity: warning
        annotations:
          summary: CampusSeat backend scrape failed
""")
