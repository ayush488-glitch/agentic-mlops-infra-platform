PROJECT = "ayush488/churn-rehearsal-euom"
COLLECTION = "wandb-registry-Churn-Rehearsal-EUOM/monthly-churn"


def readiness():
    import wandb
    result = dict(login="unknown", tracking="unknown", upload="unknown",
                  registry="unknown", download="unknown")
    try:
        api = wandb.Api(timeout=12)
        result["login"] = bool(api.viewer)
        result["tracking"] = bool(api.run(PROJECT+"/bmferg87").id)
        result["registry"] = api.artifact(COLLECTION+":candidate").qualified_name
    except Exception as exc:
        result["error"] = type(exc).__name__
    return result
