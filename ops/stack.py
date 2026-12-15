"""Seed the Compose test volume and pass local credentials through tmpfs."""

import json
import os
import subprocess
from pathlib import Path
from api.connectors.source import Tiger
from api.registry.models import verify


def compose(*args, **kw):
    subprocess.run(
        ["ops/compose", "-f", "compose.yaml", "-f", "ops/rehearsal.yaml", *args],
        check=True,
        **kw,
    )


def initialize():
    root = Path(".local")
    receipt = json.loads((root / "registration.json").read_text())
    verify(root / "download", receipt)
    if json.loads((root / "active.json").read_text())["version"] != receipt["artifact"]:
        raise ValueError("Local service mismatch")
    verifier = (root / "workspace-verifier").read_bytes()
    if len(verifier) != 80:
        raise ValueError("Missing owner verifier")
    config = {k: os.environ[k] for k in ("WANDB_API_KEY", "ANTHROPIC_API_KEY")}
    config["TIGER_READ_DSN"] = Tiger().connection_string()
    compose("up", "-d", "--no-build", "--pull", "never", "db")
    compose(
        "up",
        "-d",
        "--no-build",
        "--pull",
        "never",
        "--force-recreate",
        "--no-deps",
        "app",
        "model",
        "prometheus",
    )
    compose(
        "exec",
        "-T",
        "app",
        "sh",
        "-ec",
        "umask 077; cat > /dev/shm/owner",
        input=verifier,
    )
    compose("cp", "ops/prometheus.yml", "prometheus:/tmp/scrape.yml")
    for name in ["download", "snapshot", "active.json", "registration.json"]:
        compose("cp", str(root / name), "app:/srv/.local/")
    compose(
        "exec",
        "-T",
        "app",
        "sh",
        "-ec",
        "umask 077; cat >/dev/shm/incoming && mv /dev/shm/incoming /dev/shm/session",
        input=json.dumps(config).encode(),
    )


if __name__ == "__main__":
    initialize()
