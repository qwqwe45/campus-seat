#!/usr/bin/env python3
"""Evaluate the CampusSeat VM policies against Terraform plan JSON on stdin."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

TERRAFORM_DIR = Path(__file__).resolve().parents[1] / "terraform"
# CloudStack's user_data state function stores the SHA-1 of the exact text.
# Calculate the expected value with Terraform's own YAML serializer.
EXPECTED_DIGEST_EXPRESSION = (
    'sha1(join("\\n", ["#cloud-config", yamlencode({ '
    'disable_root = true, '
    'ssh_authorized_keys = [trimspace(file(pathexpand(var.ssh_public_key_path)))], '
    'ssh_pwauth = false '
    '})]))\n'
)


def expected_user_data_digest():
    result = subprocess.run(
        ["terraform", f"-chdir={TERRAFORM_DIR}", "console"],
        input=EXPECTED_DIGEST_EXPRESSION,
        capture_output=True,
        text=True,
        check=True,
    )
    digest = json.loads(result.stdout)
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{40}", digest):
        raise ValueError("Terraform did not return a SHA-1 digest")
    return digest


def check_instances(instances, expected_digest):
    violations = []
    if not 3 <= len(instances) <= 5:
        violations.append("Expected three to five planned VM resources")
    for instance in instances:
        after = instance["change"]["after"]
        address = instance["address"]
        if after.get("root_disk_size") != 20:
            violations.append(f"{address}: root disk must be 20 GiB")
        user_data = after.get("user_data")
        if isinstance(user_data, str) and user_data.startswith("#cloud-config\n"):
            user_data = hashlib.sha1(user_data.encode("utf-8")).hexdigest()
        if user_data != expected_digest:
            violations.append(
                f"{address}: user_data does not match SSH key-only cloud-init settings"
            )
    return violations


def main():
    plan = json.load(sys.stdin)
    instances = [
        change for change in plan.get("resource_changes", [])
        if change.get("type") == "cloudstack_instance" and change["change"].get("after")
    ]
    try:
        digest = expected_user_data_digest()
    except (OSError, subprocess.CalledProcessError, ValueError):
        print(
            "Cannot compute the expected cloud-init digest. "
            "Check Terraform initialization and the configured SSH public key file.",
            file=sys.stderr,
        )
        return 1
    violations = check_instances(instances, digest)
    if violations:
        print(*violations, sep="\n", file=sys.stderr)
        return 1
    print(f"Project policy passed for {len(instances)} VMs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
