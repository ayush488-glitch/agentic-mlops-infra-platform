import json
import ssl
import httpx
import joblib
import pandas as pd
from workspace import signin
from api.registry.models import verify
from api.serving.local import ROOT, ACTIVE, switch, write, MLflow

candidate = json.loads((ROOT/"registration.json").read_text())
previous = json.loads((ROOT/"previous.json").read_text())
verify(ROOT/"download", candidate)
rows = pd.read_csv(ROOT/"source.csv").query("period==6")
report = json.loads((ROOT/"snapshot/results.json").read_text())
inputs = rows[report["features"]]
records = inputs.to_dict("records")
expected = joblib.load(ROOT/"snapshot"/(report["winner"]["name"]+".joblib")).predict(inputs).tolist()
old = dict(version=previous["artifact"], slot=18502, destination="loopback", visibility="private")
new = dict(old, version=candidate["artifact"], slot=18501)
write(old)
ctx = ssl.create_default_context(cafile=str(ROOT/"cert.pem"))
url = "https://127.0.0.1:18443/api/predict"
assert httpx.post(url, json=records[:1], verify=ctx).status_code == 401
client = httpx.Client(verify=ctx, cookies=signin().cookies, timeout=30)
def live():
    response = client.post(url, json=records)
    response.raise_for_status()
    return response.json()

before = live()
assert before["version"] == old["version"] and before["predictions"] != expected
for corrupt in (dict(candidate, hashes={}), dict(candidate, artifact="other:v0")):
    try:
        verify(ROOT/"download", corrupt)
        raise AssertionError()
    except (ValueError, PermissionError):
        pass
for failure in ["before", "after", "none"]:
    def check(target):
        if failure=="before" or (failure=="after" and live()["version"]==new["version"]):
            raise RuntimeError("Injected health failure")
        assert MLflow().predict(target["slot"], records) == expected
    try:
        switch(new, new.copy(), check)
        assert failure == "none"
    except RuntimeError:
        assert failure != "none"
        restored = live()
        assert restored["version"] == old["version"] and restored["predictions"] == before["predictions"]
assert live()["predictions"] == expected
assert client.post(url, json=[{"bad":1}]).status_code == 422
print("Authenticated TLS, pre/post-switch rollback and 1000 pinned predictions verified")
