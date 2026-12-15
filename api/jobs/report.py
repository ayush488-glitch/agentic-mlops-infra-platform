"""Read-only post-selection measurements for the browser."""

import json
import math
import time
from pathlib import Path

import httpx
import joblib
import pandas as pd
from sklearn.metrics import roc_auc_score

from api.ml.compare import FEATURES, metrics
from api.storage.snapshot import sha


def history():
    end = int(time.time())
    values = []
    try:
        result = httpx.get(
            "http://127.0.0.1:18504/api/v1/query_range",
            params={
                "query": "histogram_quantile(0.95,rate(prediction_seconds_bucket[1m]))",
                "start": end - 900,
                "end": end,
                "step": 15,
            },
            timeout=3,
        ).json()["data"]["result"]
        if result:
            values = [
                [stamp, round(1000 * float(v), 2)]
                for stamp, v in result[0]["values"]
                if math.isfinite(float(v))
            ]
    except httpx.HTTPError:
        pass
    return values


def report(item):
    operations = item["operations"]

    def result(stage):
        return operations[stage]["receipt"]["result"]

    if operations.get("Evaluate", {}).get("status") != "done":
        return {}
    root = Path(".local/requests") / item["id"] / "snapshot"
    if not root.exists():
        root = Path(".local/snapshot")
    manifest = json.loads((root / "manifest.json").read_text())
    for name in ["data.csv", "split.csv", "baseline.joblib", "challenger.joblib"]:
        if sha(root / name) != manifest[name]:
            raise ValueError("Snapshot changed")
    if result("Version")["data.csv"] != manifest["data.csv"]:
        raise ValueError("Request source mismatch")
    frame = pd.read_csv(root / "data.csv")
    splits = pd.read_csv(root / "split.csv")
    test = frame[frame.period == 6]
    experiment = result("Experiment")
    models = {}
    for kind in ("baseline", "challenger"):
        model = joblib.load(root / (kind + ".joblib"))
        validation = max(
            (
                r
                for r in experiment["candidates"]
                if r["name"] == kind and r["contacts"] <= experiment["capacity"]
            ),
            key=lambda r: (r["estimated_value"], r["f1"]),
        )
        scores = model.predict_proba(test[FEATURES])[:, 1]
        models[kind] = dict(
            **metrics(test.churn, scores, validation["cutoff"]),
            auc=float(roc_auc_score(test.churn, scores)),
            cutoff=validation["cutoff"],
        )
    winner = experiment["winner"]["name"]
    if models[winner]["caught"] != result("Evaluate")["caught"]:
        raise ValueError("Held-out evidence changed")
    checks = [
        ("No future cancellation dates", "cancelled_at" not in experiment["features"]),
        ("One row per subscriber", frame.subscriber_id.is_unique),
        (
            "Training ends before testing",
            frame[frame.period <= 4].as_of.max() < test.as_of.min(),
        ),
        ("No shared account IDs", splits.subscriber_id.is_unique),
        (
            "Training outcomes are mature",
            result("Validate")["known"] == result("Validate")["rows"],
        ),
        ("Both outcome classes present", frame[frame.period <= 4].churn.nunique() == 2),
        (
            "Within validation contact limit",
            experiment["winner"]["contacts"] <= experiment["capacity"],
        ),
        (
            "Snapshot matches the source",
            manifest["data.csv"] == result("Ingest")["sha256"],
        ),
        (
            "Held-out predictions reproduced",
            models[winner]["f1"] == result("Evaluate")["f1"],
        ),
    ]
    info = dict(models=models, checks=[(name, bool(ok)) for name, ok in checks])
    if operations.get("Detect change", {}).get("status") == "done":
        model = joblib.load(root / (winner + ".joblib"))
        recent = frame[frame.period.isin([6, 7])].copy()
        recent["flag"] = (
            model.predict_proba(recent[FEATURES])[:, 1] >= models[winner]["cutoff"]
        ).astype(int)
        recent["batch"] = (
            recent.groupby("period").cumcount() // 250 + (recent.period - 6) * 4
        )
        info.update(
            by_plan=recent.groupby(["batch", "plan"])
            .size()
            .unstack(fill_value=0)
            .to_dict("list"),
            flagged=recent.groupby("batch").flag.sum().tolist(),
            latency=history(),
        )
    return info
