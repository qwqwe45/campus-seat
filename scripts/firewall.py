"""Replace the previous set of CampusSeat UFW rules after installing new rules."""
import json
from pathlib import Path
import subprocess
import sys

role, self_ip, edge, operator, cidr, *apps = sys.argv[1:]
path = Path("/etc/campusseat/ufw-rules.json")
old = json.loads(path.read_text()) if path.exists() else []
rules = [[operator, "any", "22"]]
if role == "edge":
    rules += [[cidr, self_ip, "443"], [operator, self_ip, "9090"]]
elif role == "data":
    rules += [[app, self_ip, "9000"] for app in apps]
    rules += [[edge, self_ip, "9100"]]
else:
    rules += [[edge, self_ip, port] for port in ("8000", "9100")]
for source, destination, port in old:
    if [source, destination, port] not in rules:
        subprocess.run(
            ["ufw", "--force", "delete", "allow", "from", source, "to", destination,
             "port", port, "proto", "tcp"], check=True
        )
temporary = path.with_suffix(".tmp")
temporary.write_text(json.dumps(rules) + "\n")
temporary.replace(path)
