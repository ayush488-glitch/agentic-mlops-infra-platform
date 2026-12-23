"""Offline evidence gate. Never provisions, authorizes or destroys infrastructure."""

import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from api.db.store import fingerprint
from api.storage.snapshot import sha
from api.registry.models import verify


def require(value, reason):
    if not value:
        raise ValueError(reason)


def checked(path, digest):
    require(
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_size
        and sha(path) == digest,
        f"Missing or altered {path.name}",
    )
    return path


def restore(root, hashes, source, version):
    # All serialized objects must be pinned by the independent review before loading.
    import pandas as pd
    import mlflow.sklearn
    import joblib
    import numpy as np

    def artifact(name):
        return checked(root / name, hashes[name])

    record = json.loads(artifact("registration.json").read_text())
    verify(root / "download", record)
    require(version == record["artifact"], "Wrong release")
    for name in (
        "baseline.joblib",
        "challenger.joblib",
        "data.csv",
        "split.csv",
        "results.json",
    ):
        artifact("snapshot/" + name)
    require(hashes["snapshot/data.csv"] == source, "Wrong source")
    rows = pd.read_csv(root / "snapshot/data.csv")
    split = pd.read_csv(root / "snapshot/split.csv")
    data = rows.merge(
        split, on=["subscriber_id", "period", "as_of"], validate="one_to_one"
    )
    require(len(data) == len(rows) == len(split) == 9000, "Invalid restored partitions")
    results = json.loads((root / "snapshot/results.json").read_text())
    name = results["winner"]["name"]
    require(name in ("baseline", "challenger"), "Unexpected winner")
    x = data.loc[data.partition == "test", results["features"]]
    require(len(x) == 1000, "Wrong holdout")
    local = joblib.load(root / "snapshot" / (name + ".joblib"))
    pinned = mlflow.sklearn.load_model(str((root / "download").resolve()))
    np.testing.assert_array_equal(local[:-1].transform(x), pinned[:-1].transform(x))
    predicted = pinned.predict(x)
    np.testing.assert_array_equal(local.predict(x), predicted)
    return fingerprint(predicted.tolist())


def gate(root, trusted_digest, origin, build, source):
    receipt = json.loads(checked(root / "receipt.json", trusted_digest).read_text())
    url = urlsplit(origin)
    require(
        url.scheme == "https"
        and url.hostname
        and "." in url.hostname
        and not url.username
        and not url.password
        and url.hostname not in ("127.0.0.1", "localhost")
        and origin == "https://" + url.hostname,
        "Expected approved HTTPS hostname",
    )
    require(
        receipt["origin"] == origin
        and receipt["provider"] == "DigitalOcean"
        and receipt["commit"] == build
        and receipt["source"] == source,
        "Wrong pilot or build",
    )
    require(
        receipt["vm"]
        and receipt["restore_host"]
        and receipt["vm"] != receipt["restore_host"]
        and receipt["operator"]
        and receipt["reviewer"]
        and receipt["operator"] != receipt["reviewer"],
        "Independent reviewer and restore host required",
    )
    evidence = receipt["evidence"]
    for key in [
        "authorization",
        "expiry",
        "recovery",
        "costs",
        *[f"AC-{n}" for n in range(1, 18)],
    ]:
        checked(root / (key + ".json"), evidence[key])
        entry = json.loads((root / (key + ".json")).read_text())
        require(
            entry["id"] == key
            and entry["commit"] == build
            and entry["origin"] == origin
            and entry["source"] == source
            and entry["passed"] is True
            and entry["observations"],
            f"Invalid {key}",
        )
    item = json.loads(checked(root / "request.json", evidence["request"]).read_text())
    require(
        item["approval"] == fingerprint(item["plan"])
        and any(e.get("approval") == item["approval"] for e in item["events"]),
        "Missing approval history",
    )
    stages = {s["name"] for s in item["plan"]["steps"]}
    require(
        len(stages) == 12
        and stages == set(item["operations"])
        and all(
            op["status"] == "done"
            and op["receipt"]["id"] == fingerprint([item["id"], name, item["plan"]])
            for name, op in item["operations"].items()
        ),
        "Incomplete job history",
    )
    require(
        item["operations"]["Ingest"]["receipt"]["result"]["sha256"] == source
        and item["operations"]["Serve"]["receipt"]["result"]["version"]
        == receipt["version"],
        "Wrong served version or input",
    )
    require(
        restore(root, receipt["files"], source, receipt["version"])
        == receipt["predictions"],
        "Hosted and restored prediction hashes differ",
    )
    print(
        "Matched hosted evidence and recovered holdout. Teardown requires separate authorization."
    )


if __name__ == "__main__":
    names = [
        "PILOT_RESTORE",
        "REVIEWED_RECEIPT_SHA256",
        "PILOT_ORIGIN",
        "PILOT_SOURCE_SHA256",
    ]
    if not all(os.getenv(k) for k in names):
        raise SystemExit(
            "BLOCKED – approved pilot and independent restore evidence required"
        )
    path, digest, origin, source = map(os.environ.get, names)
    require(
        all(re.fullmatch("[a-f0-9]{64}", s) for s in (digest, source)), "Invalid hash"
    )
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    gate(Path(path), digest, origin, commit, source)
