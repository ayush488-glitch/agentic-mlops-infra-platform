import json
import ssl
import time
import httpx
import pandas as pd
from workspace import signin
from api.monitoring.signals import drift, quality, signals
from api.ml.validation import FEATURES, validate
from api.serving.local import ROOT

data = pd.read_csv(ROOT/"source.csv")
ref, later = [data[data.period==i] for i in (6,7)]
assert validate(later, "2025-11-01")["ready"]
assert not drift(ref, ref)["shifted"]
change = drift(ref, later)
assert "sessions_14d" in change["shifted"]
client = httpx.Client(verify=ssl.create_default_context(cafile=str(ROOT/"cert.pem")), cookies=signin().cookies)
url = "https://127.0.0.1:18443/api/predict"
before = signals()
values = client.post(url, json=later[FEATURES].to_dict("records")).json()["predictions"]
assert client.post(url, json=[{}]).status_code == 422
predictions = later[["subscriber_id"]].assign(prediction=values)
assert quality(predictions, later.iloc[:0])["unknown"] == len(later)
outcomes = quality(predictions, later)
for _ in range(10):
    service = signals()
    if all(service[k] == (before[k] or 0)+1 for k in ["success", "errors"]):
        break
    time.sleep(.5)
else:
    raise AssertionError(service)
report = dict(service=service, drift=change, outcomes=outcomes)
(ROOT/"monitor.json").write_text(json.dumps(report))
print(report)
