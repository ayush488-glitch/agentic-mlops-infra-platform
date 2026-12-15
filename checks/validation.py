import pandas as pd
from api.ml.validation import validate

data = pd.read_csv(".local/source.csv")
for period in (1, 7):
    x = data[data.period == period].copy()
    def check(frame, cutoff="2025-11-01"):
        return validate(frame, cutoff)["issues"]
    assert not check(x)
    assert "immature outcomes" in check(x, x.as_of.iloc[0])
    for field, value, reason in [("churn", None, "missing cancellation history"),
                                 ("churn", 0, "need both classes"), ("sessions_14d", -1, "invalid sessions_14d"),
                                 ("plan", None, "missing plan"), ("subscriber_id", 1, "duplicate subscriber")]:
        assert reason in check(x.assign(**{field:value}))
    assert "too few outcomes" in check(x.assign(churn=(x.index % 100 == 0).astype(int)))
print("GX checks passed for initial and later snapshots")
