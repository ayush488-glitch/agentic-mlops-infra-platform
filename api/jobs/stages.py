"""Operations for one synthetic request. Only summarized evidence leaves a step."""

import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from api.ml.validation import FEATURES, validate
from api.ml.compare import compare
from api.ml.retrain import retrain
from api.storage.snapshot import Dvc, sha
from api.registry.models import verify
from api.monitoring.signals import signals, quality, drift

CATALOG = [
    ("Ingest", "Tiger Data", "Read 9,000 approved synthetic rows"),
    ("Validate", "Great Expectations", "Check dates, fields and mature outcomes"),
    ("Prepare", "scikit-learn", "Exclude future information and identifiers"),
    ("Version", "DVC", "Freeze source and dated partitions"),
    ("Experiment", "scikit-learn", "Compare two classifiers and eight cutoffs"),
    ("Evaluate", "scikit-learn", "Reveal the untouched test period"),
    (
        "Register",
        "W&B",
        "Reconcile the existing synthetic candidate and verify its bytes",
    ),
    ("Deploy", "MLflow", "Verify the existing private test slot without replacing it"),
    ("Serve", "MLflow", "Compare 1,000 predictions with the selected model"),
    ("Monitor", "Prometheus", "Read service counters and latency"),
    (
        "Detect change",
        "Evidently",
        "Compare usage distributions and join delayed labels",
    ),
    ("Retrain", "scikit-learn", "Compare a later fit without promotion"),
]
ROOT = Path(".local")


class Steps:
    def __init__(self, key, source, registry, serving):
        self.root = ROOT / "requests" / key
        self.root.mkdir(exist_ok=True, parents=True)
        self.source, self.registry, self.serving = source, registry, serving

    def invoke(self, name):
        root = self.root
        csv = root / "source.csv"
        frozen = root / "snapshot"
        if name == "Ingest":
            frame = self.source.read(
                "rehearsal.subscriptions", 9000, approved=True, training=True
            )
            frame.to_csv(csv, index=False)
            if (
                sha(csv)
                != "eedc86a69f2af0850e301e174056dcf7642289f50495d726c51a4adcda1b4540"
            ):
                raise ValueError("Seed changed")
            return dict(
                rows=len(frame),
                cutoff=str(frame.as_of.max()),
                duplicates=0,
                excluded=0,
                sha256=sha(csv),
            )
        data = pd.read_csv(csv)
        if name == "Validate":
            result = validate(data[data.period <= 4], "2025-05-05")
            if not result["ready"]:
                raise ValueError("Invalid training data")
            return result
        if name == "Prepare":
            return dict(inputs=FEATURES, excluded=sorted(set(data) - set(FEATURES)))
        if name == "Version":
            return Dvc(frozen, root / "archive").freeze(csv)
        if name == "Experiment":
            result = compare(Dvc(frozen, root / "archive"))
            return {k: v for k, v in result.items() if k != "test"}
        report = json.loads((frozen / "results.json").read_text())
        if name == "Evaluate":
            return report["test"]
        receipt = json.loads((ROOT / "registration.json").read_text())
        if name == "Register":
            prior = json.loads((ROOT / "snapshot/results.json").read_text())
            if report != prior:
                raise PermissionError("Changed candidate needs a new registration")
            self.registry.fetch(receipt, root / "download")
            return dict(
                version=receipt["artifact"],
                run=receipt["run"],
                files=len(receipt["hashes"]),
                visibility=receipt["visibility"],
                reused=True,
            )
        live = json.loads((ROOT / "active.json").read_text())
        if live["version"] != receipt["artifact"]:
            raise PermissionError("Live version changed")
        if name == "Deploy":
            verify(root / "download", receipt)
            return dict(
                live=live["version"], destination=live["destination"], replaced=False
            )
        if name == "Serve":
            inputs = data.loc[data.period == 6, FEATURES]
            model = joblib.load(frozen / (report["winner"]["name"] + ".joblib"))
            values = self.serving.predict(live["slot"], inputs.to_dict("records"))
            np.testing.assert_array_equal(values, model.predict(inputs))
            return dict(matched=len(values), version=live["version"])
        if name == "Monitor":
            return signals()
        if name == "Detect change":
            reference, later = [data[data.period == i] for i in (6, 7)]
            if not validate(later, "2025-11-01")["ready"]:
                raise ValueError("Broken feed")
            predictions = self.serving.predict(
                live["slot"], later[FEATURES].to_dict("records")
            )
            result = dict(
                drift=drift(reference, later),
                outcomes=quality(
                    later[["subscriber_id"]].assign(prediction=predictions), later
                ),
            )
            (root / "monitor.json").write_text(json.dumps(result))
            return result
        if name == "Retrain":
            return retrain(
                root, json.loads((root / "monitor.json").read_text()), allowance=1
            )
        raise ValueError("Unknown step")


class Operation:
    def __init__(self, steps, name):
        self.steps, self.name = steps, name

    def submit(self, op):
        result = self.steps.invoke(self.name)
        receipt = dict(id=op, status="done", result=result)
        path = self.steps.root / op
        path.with_suffix(".tmp").write_text(json.dumps(receipt))
        path.with_suffix(".tmp").replace(path)
        return receipt

    def lookup(self, op):
        path = self.steps.root / op
        return (
            json.loads(path.read_text())
            if path.exists()
            else dict(id=op, status="unknown")
        )


DEPENDENCIES = {
    "Ingest": [],
    "Validate": ["Ingest"],
    "Prepare": ["Validate"],
    "Version": ["Validate"],
    "Experiment": ["Version", "Prepare"],
    "Evaluate": ["Experiment"],
    "Register": ["Evaluate"],
    "Deploy": ["Register"],
    "Serve": ["Deploy"],
    "Monitor": ["Serve"],
    "Detect change": ["Serve"],
    "Retrain": ["Monitor", "Detect change"],
}
