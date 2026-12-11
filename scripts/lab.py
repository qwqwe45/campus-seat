#!/usr/bin/env python3
"""Provision services on the four student lab VMs created by Terraform."""
import argparse
import ipaddress
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def ssh(ip, command, key, **kwargs):
    options = [
        "-i", str(key), "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=8",
    ]
    return subprocess.run(["ssh", *options, f"ubuntu@{ip}", command], check=True, **kwargs)


def hosts():
    result = subprocess.run(
        ["terraform", f"-chdir={ROOT / 'terraform'}", "output", "-json", "hosts"],
        check=True, capture_output=True, text=True,
    )
    values = json.loads(result.stdout)
    if "edge" not in values or "data" not in values or "app-01" not in values:
        raise ValueError("Terraform output is missing required roles")
    for role, address in values.items():
        if not re.fullmatch(r"edge|data|app-0[1-3]", role):
            raise ValueError(f"Unexpected Terraform role: {role}")
        if not ipaddress.IPv4Address(address).is_private:
            raise ValueError("Expected a private address")
    return values


def seen_source(ip, key):
    output = ssh(
        ip, """printf '%s\n' "${SSH_CONNECTION%% *}" """, key,
        capture_output=True, text=True,
    )
    return str(ipaddress.IPv4Address(output.stdout.strip()))


def deploy(values, key, cache, cidr, edge_only):
    edge, data = values["edge"], values["data"]
    roles = sorted(role for role in values if role.startswith("app-"))
    addresses = [values[role] for role in roles]
    order = ["edge"] if edge_only else ["data", *roles, "edge"]
    with tempfile.TemporaryFile() as payload:
        subprocess.run(
            ["tar", "--exclude=__pycache__", "-czf", "-", "app", "config", "scripts"],
            cwd=ROOT, stdout=payload, check=True,
        )
        for role in order:
            ip = values[role]
            print(f"Configuring {role}", flush=True)
            ssh(ip, "cloud-init status --wait", key)
            operator = seen_source(ip, key)
            client = cidr or f"{operator}/32"
            payload.seek(0)
            ssh(
                ip, "sudo install -d -m 0755 /opt/campusseat && "
                "sudo tar -xzf - --no-same-owner -C /opt/campusseat",
                key, stdin=payload,
            )
            args = [role, ip, edge, data, operator, client, cache, *addresses]
            ssh(ip, "sudo bash /opt/campusseat/scripts/configure.sh " + shlex.join(args), key)
    print(f"Service: https://{edge}/")
    print(f"Prometheus: http://{edge}:9090/")


def download(ip, command, destination, key):
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with destination.open("xb") as file:
            try:
                ssh(ip, command, key, stdout=file)
            except subprocess.CalledProcessError:
                destination.unlink()
                raise
    except FileExistsError as error:
        raise SystemExit(f"Choose a new output filename: {destination}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, default=Path("~/.ssh/campusseat_ed25519"))
    subcommands = parser.add_subparsers(dest="action", required=True)
    configure = subcommands.add_parser("deploy")
    configure.add_argument("--cache", choices=["on", "off"], default="on")
    configure.add_argument("--service-cidr", type=ipaddress.IPv4Network)
    configure.add_argument("--edge-only", action="store_true")
    cert = subcommands.add_parser("cert")
    cert.add_argument("destination", type=Path)
    backup = subcommands.add_parser("backup")
    backup.add_argument("destination", type=Path)
    restore = subcommands.add_parser("restore")
    restore.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    values = hosts()
    key = args.key.expanduser()
    if args.action == "deploy":
        if args.service_cidr is not None and not args.service_cidr.subnet_of(
            ipaddress.IPv4Network("10.8.0.0/24")
        ):
            parser.error("--service-cidr must be inside the documented DKU lab VPN range")
        deploy(values, key, args.cache, str(args.service_cidr or ""), args.edge_only)
    elif args.action == "cert":
        download(values["edge"], "sudo cat /etc/nginx/campusseat/tls.crt", args.destination, key)
    elif args.action == "backup":
        download(
            values["data"], "sudo systemctl start seat-backup.service && "
            "sudo bash -c 'cd /var/lib/campusseat/backups && "
            "latest=$(ls -1t seats-*.sqlite3 | head -1) && test -n \"$latest\" && cat -- \"$latest\"'",
            args.destination, key,
        )
    else:
        with args.snapshot.open("rb") as snapshot:
            ssh(
                values["data"],
                "sudo bash /opt/campusseat/scripts/restore.sh",
                key, stdin=snapshot,
            )


if __name__ == "__main__":
    main()
