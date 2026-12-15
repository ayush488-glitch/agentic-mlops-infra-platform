import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from api.ml.validation import FEATURES
from api.storage.snapshot import sha


def metrics(y, scores, cutoff):
    pred = scores >= cutoff
    tn, fp, fn, tp = map(int, confusion_matrix(y, pred, labels=[0, 1]).ravel())
    precision, recall, f1, _ = precision_recall_fscore_support(y, pred, average="binary", zero_division=0)
    return dict(precision=float(precision), recall=float(recall), f1=float(f1), caught=tp,
                missed=fn, false_alarms=fp, true_negatives=tn, contacts=tp+fp, estimated_value=10*tp-2*(tp+fp))


def fit(train, kind):
    if set(train.churn.unique()) != {0, 1}:
        raise ValueError("Expected mature binary labels")
    prep = ColumnTransformer([("numeric", StandardScaler(), [c for c in FEATURES if c != "plan"]),
                              ("plan", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["plan"])])
    classifier = {"baseline": LogisticRegression(max_iter=500),
                  "challenger": HistGradientBoostingClassifier(max_iter=80, random_state=17)}[kind]
    return make_pipeline(prep, classifier).fit(train[FEATURES], train.churn)


def select(train, validation, folder, capacity):
    candidates = []
    for kind in ("baseline", "challenger"):
        model = fit(train, kind)
        joblib.dump(model, folder / (kind+".joblib"))
        scores = model.predict_proba(validation[FEATURES])[:, 1]
        for threshold in (.2, .3, .4, .5, .6, .7, .8, .9):
            report = metrics(validation.churn, scores, threshold)
            candidates.append(dict(name=kind, cutoff=threshold, **report))
    feasible = [r for r in candidates if r["contacts"] <= capacity]
    best = max(feasible, key=lambda r: (r["estimated_value"], r["f1"]), default=None)
    if not best or best["estimated_value"] <= 0:
        raise ValueError("Neither candidate satisfies the illustrative limit")
    return dict(winner=best, candidates=candidates, features=FEATURES, capacity=capacity,
                assumptions="Demo only. 10 units per cancellation caught, 2 per contact. No observed intervention effect.")


def compare(archive, capacity=150):
    root = archive.root
    manifest = json.loads((root/"manifest.json").read_text())
    for file in ["data.csv", "split.csv"]:
        if sha(root/file) != manifest[file]:
            raise ValueError("Inputs changed")
    data = pd.read_csv(root/"data.csv").merge(pd.read_csv(root/"split.csv"),
                                              on=["subscriber_id", "period", "as_of"], validate="one_to_one")
    result = select(data[data.partition=="train"], data[data.partition=="validation"], root, capacity)
    best = result["winner"]
    model = joblib.load(root/(best["name"]+".joblib"))
    test = data[data.partition=="test"]
    result["test"] = metrics(test.churn, model.predict_proba(test[FEATURES])[:, 1], best["cutoff"])
    result["inputs"] = {f: manifest[f] for f in ("data.csv", "split.csv")}
    (root/"results.json").write_text(json.dumps(result))
    archive.save("baseline.joblib", "challenger.joblib", "results.json")
    return result
