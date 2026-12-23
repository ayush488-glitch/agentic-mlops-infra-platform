import json
from pathlib import Path
import mlflow.sklearn
from api.registry.models import Wandb, package

base = Path(".local")
provider = Wandb()
try:
    provider.publish(None, {}, "restricted")
    raise AssertionError()
except PermissionError:
    pass
record = base/"registration.json"
if not record.exists():
    if (base/"published.json").exists() or (base/"bundle").exists():
        raise RuntimeError("Reconcile prior publication before attempting again")
    meta = package(base/"snapshot", base/"bundle")
    receipt = provider.publish(base/"bundle", meta, "organization")
    record.write_text(json.dumps(receipt))
receipt = json.loads(record.read_text())
provider.fetch(receipt, base/"download")
model = mlflow.sklearn.load_model(str(base/"download"))
print("Verified", receipt["artifact"], receipt["run"], len(receipt["hashes"]), "files", type(model).__name__)
