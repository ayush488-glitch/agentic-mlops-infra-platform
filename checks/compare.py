from pathlib import Path
from tempfile import TemporaryDirectory
import joblib
import numpy as np
import pandas as pd
from api.ml.compare import compare, fit, FEATURES, select
from api.storage.snapshot import Dvc

store = Dvc(".local/snapshot", ".local/archive")
result = compare(store)
best = result["winner"]
assert best["contacts"] <= result["capacity"]
assert not {"cancelled_at", "churn", "subscriber_id"}.intersection(FEATURES)
data = pd.read_csv(store.root/"data.csv")
try:
    fit(data.assign(churn=0.25), "baseline")
    raise AssertionError()
except ValueError:
    pass
with TemporaryDirectory() as tmp:
    restored = Dvc(tmp, ".local/archive")
    restored.restore(store.root)
    name = best["name"]+".joblib"
    def transform(root):
        return joblib.load(root/name)[:-1].transform(data[FEATURES])
    np.testing.assert_array_equal(transform(store.root), transform(restored.root))
    data.loc[data.period==6, "churn"] = 1 - data.loc[data.period==6, "churn"]
    assert select(data[data.period<5], data[data.period==5], Path(tmp), 150)["winner"] == best
print("Validation", best, "test", result["test"])
