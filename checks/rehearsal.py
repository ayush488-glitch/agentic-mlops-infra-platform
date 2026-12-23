"""Observe a browser-approved request via the public API during a bounded Compose run."""

import json
import os
import subprocess
import time
from pathlib import Path
from workspace import signin


def observe():
    client = signin()
    target = os.getenv("REQUEST_PREFIX")
    archive = Path(".local/rehearsal.json")
    prior = None if target else json.loads(archive.read_text())
    if prior:
        target = prior["request"]
    ids = [key for key in client.get("/api/requests").json() if key.startswith(target)]
    assert len(ids) == 1
    key = ids[0]
    probes = []
    started = time.monotonic()
    while time.monotonic() - started < 300:
        item = client.get("/api/requests/" + key).json()
        last = item["events"][-1]
        active = [k for k, v in item["operations"].items() if v["status"] == "pending"]
        if last.get("paused") or last.get("receipt", {}).get("status") == "unknown":
            raise RuntimeError(
                (last["step"], last.get("paused"), last.get("receipt", {}).get("error"))
            )
        begin = time.monotonic()
        response = client.post(
            "/api/predict",
            json=[
                dict(
                    tenure=30, plan="pro", sessions_14d=8, support_30d=0, late_payment=0
                )
            ],
        )
        response.raise_for_status()
        latency = time.monotonic() - begin
        assert response.json()["version"].endswith("/workspace-churn:v0")
        probes.append(dict(active=active, latency=latency))
        if last["step"] == "finished":
            break
        time.sleep(0.5)
    assert last["step"] == "finished"
    if prior:
        print("Rechecking saved concurrency measurements and current request receipts")
        probes = prior["probes"]
        assert all(p["latency"] > 0 for p in probes)
    assert len(item["operations"]) == 12
    for name, operation in item["operations"].items():
        assert operation["status"] == "done" and operation["receipt"]["id"]
        assert any(
            e.get("step") == name
            and e.get("phase") == "final"
            and e.get("choice") == "RUN"
            for e in item["events"]
        )
    assert any("Experiment" in p["active"] or "Retrain" in p["active"] for p in probes)
    ids = subprocess.check_output(
        [
            "docker",
            "ps",
            "--filter",
            "label=com.docker.compose.project=agentic-mlops",
            "-q",
        ],
        text=True,
    ).split()
    assert len(ids) == 4
    limits = subprocess.check_output(
        ["docker", "inspect", "--format", "{{.HostConfig.Memory}}", *ids], text=True
    )
    values = list(map(int, limits.split()))
    assert min(values) > 0 and sum(values) <= 4 * 1024**3
    evidence = dict(
        request=key, limits=values, probes=probes, elapsed=time.monotonic() - started
    )
    if prior:
        recorded = list(prior["limits"])
        if len(recorded) == 5:
            # Historical observations used a fifth 128 MiB Mailpit service.
            recorded.remove(128 * 1024**2)
            print("Comparing four application limits with the pre-password observation")
        assert sorted(values) == sorted(recorded)
    else:
        archive.write_text(json.dumps(evidence))
    print(
        key,
        len(probes),
        "probes, max seconds",
        max(p["latency"] for p in probes),
        "limits",
        sum(values),
    )


if __name__ == "__main__":
    observe()
