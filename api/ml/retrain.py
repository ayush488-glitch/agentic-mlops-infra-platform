import json
import joblib
import pandas as pd
from api.ml.compare import FEATURES, metrics, select
from api.ml.validation import validate


def recommend(rounds):
    if all(r["new"]["estimated_value"] > r["current"]["estimated_value"] and
           r["new"]["contacts"] <= 150 for r in rounds) and rounds:
        return "request release approval"
    return "retain current"


def retrain(root, report, *, allowance):
    if allowance < 1:
        raise PermissionError("No approved training runs left")
    baseline = json.loads((root/"snapshot/results.json").read_text())
    if report["outcomes"]["unknown"] or not report["outcomes"]["known"]:
        raise ValueError("Wait for labels")
    if report["outcomes"]["metrics"]["f1"] >= baseline["test"]["f1"]:
        return {"decision": "retain current"}
    data = pd.read_csv(root/"snapshot/data.csv")
    train, validation, test = [data[data.period==p] for p in (7,8,9)]
    for frame in (train, validation, test):
        if not validate(frame, "2025-11-01")["ready"]:
            raise ValueError("Later period failed validation")
    folder = root/"retrained"
    folder.mkdir(exist_ok=True)
    chosen = select(train, validation, folder, 150)["winner"]
    rounds = [{"period": 8}, {"period": 9}]
    for name, path, best in [("current",root/"snapshot",baseline["winner"]), ("new",folder,chosen)]:
        model = joblib.load(path/(best["name"]+".joblib"))
        for result, frame in zip(rounds, [validation, test]):
            result[name] = metrics(frame.churn, model.predict_proba(frame[FEATURES])[:,1], best["cutoff"])
    return dict(rounds=rounds, candidate=chosen, decision=recommend(rounds), promoted=False)
