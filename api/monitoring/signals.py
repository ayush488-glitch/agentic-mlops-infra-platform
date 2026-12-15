import re
import httpx
from prometheus_client import Counter, Histogram

calls = Counter("prediction_requests", "Prediction responses", ["status"])
latency = Histogram("prediction_seconds", "Server response time")


def signals():
    queries = {"success": 'prediction_requests_total{status="200"}',
               "errors": 'sum(prediction_requests_total{status!="200"})',
               "p95": "histogram_quantile(0.95,rate(prediction_seconds_bucket[1m]))",
               "availability": 'avg_over_time(up{job="prediction"}[5m])',
               "samples": 'count_over_time(up{job="prediction"}[5m])'}
    result = {}
    for name, query in queries.items():
        rows = httpx.get("http://127.0.0.1:18504/api/v1/query", params={"query":query}).json()["data"]["result"]
        result[name] = float(rows[0]["value"][1]) if rows and rows[0]["value"][1] not in ("NaN","+Inf") else None
    return result


def drift(reference, current):
    from evidently import Dataset, DataDefinition, Report
    from evidently.presets import DataDriftPreset
    numeric = ["tenure", "sessions_14d", "support_30d"]
    categories = ["plan", "late_payment"]
    def dataset(x):
        return Dataset.from_pandas(x[numeric+categories], data_definition=DataDefinition(
            numerical_columns=numeric, categorical_columns=categories))
    report = Report([DataDriftPreset(drift_share=.15)]).run(reference_data=dataset(reference), current_data=dataset(current))
    metrics = report.dict()["metrics"]
    fields = {re.search(r"column=([^,]+)", m["metric_name"])[1]: float(m["value"]) for m in metrics[1:]}
    return dict(reference=len(reference), current=len(current), share=metrics[0]["value"]["share"],
                p_values=fields, shifted=[k for k,v in fields.items() if v < .05])


def quality(predictions, labels):
    from api.ml.compare import metrics
    joined = predictions.merge(labels[["subscriber_id","churn"]], how="left", validate="one_to_one")
    known = joined.dropna(subset=["churn"])
    return dict(unknown=len(joined)-len(known), known=len(known),
                metrics=metrics(known.churn.astype(int), known.prediction, .5) if len(known) else None)


async def measure(request, call_next):
    if request.url.path != "/api/predict":
        return await call_next(request)
    status = 500
    try:
        with latency.time():
            result = await call_next(request)
            status = result.status_code
            return result
    finally:
        calls.labels(str(status)).inc()
