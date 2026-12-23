import os
from functools import cache

os.environ["GX_ANALYTICS_ENABLED"] = "false"
import great_expectations as gx
import pandas as pd

FEATURES = ["tenure", "plan", "sessions_14d", "support_30d", "late_payment"]


@cache
def definition():
    source = gx.get_context(mode="ephemeral").data_sources.add_pandas(name="snapshot")
    return source.add_dataframe_asset(name="subscriptions").add_batch_definition_whole_dataframe("rows")


def validate(frame, cutoff, minimum=30):
    missing = sorted(set(FEATURES + ["subscriber_id", "churn", "as_of"]) - set(frame))
    if missing:
        return {"issues": ["missing "+name for name in missing], "ready": False}
    batch = definition().get_batch(batch_parameters={"dataframe": frame})
    e = gx.expectations
    checks = {
        "duplicate subscriber": e.ExpectColumnValuesToBeUnique(column="subscriber_id"),
        "invalid plan": e.ExpectColumnValuesToBeInSet(column="plan", value_set=["pro", "basic", "plus"]),
        "invalid outcome": e.ExpectColumnValuesToBeInSet(column="churn", value_set=[0, 1]),
        "invalid payment": e.ExpectColumnValuesToBeInSet(column="late_payment", value_set=[0, 1]),
    }
    for col in ("tenure", "support_30d", "sessions_14d"):
        checks["invalid "+col] = e.ExpectColumnValuesToBeBetween(column=col, min_value=0, max_value=100 if col=="sessions_14d" else None)
    issues = ["missing "+c for c in FEATURES+["subscriber_id"] if frame[c].isna().any()]
    for name, rule in checks.items():
        if not batch.validate(rule).success:
            issues.append(name)
    for col in set(FEATURES) - {"plan"}:
        if not pd.api.types.is_numeric_dtype(frame[col]):
            issues.append("wrong type "+col)
    dates = pd.to_datetime(frame.as_of, errors="coerce")
    mature = dates + pd.Timedelta(days=30) <= pd.Timestamp(cutoff)
    known = frame.churn[mature].dropna()
    if dates.isna().any():
        issues.append("invalid snapshot date")
    if not mature.all():
        issues.append("immature outcomes")
    if len(known) < mature.sum():
        issues.append("missing cancellation history")
    if known.nunique() < 2:
        issues.append("need both classes")
    elif known.value_counts().min() < minimum:
        issues.append("too few outcomes")
    return dict(ready=not issues, issues=issues, rows=len(frame), known=len(known),
                duplicates=int(frame.subscriber_id.duplicated().sum()), minimum_per_class=minimum)
