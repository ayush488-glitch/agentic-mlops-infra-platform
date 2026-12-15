import json
import platform
import re
import subprocess
from pathlib import Path
from typing import Protocol

from api.registry.access import PROJECT, COLLECTION
from api.storage.snapshot import sha


class Registry(Protocol):
    def publish(self, folder, metadata, visibility): ...
    def fetch(self, receipt, destination): ...


def hashes(folder):
    return {str(p.relative_to(folder)): sha(p) for p in folder.rglob("*") if p.is_file()}


def verify(folder, receipt):
    if not re.fullmatch(PROJECT + r"/workspace-churn:v[0-9]+", receipt["artifact"]):
        raise PermissionError("Untrusted origin or mutable alias")
    if hashes(folder) != receipt["hashes"] or "model.pkl" not in receipt["hashes"]:
        raise ValueError("Artifact contents changed")


def package(root, folder):
    import joblib
    import mlflow.sklearn
    import pandas as pd
    import sklearn
    from mlflow.models import infer_signature
    report = json.loads((root/"results.json").read_text())
    manifest = json.loads((root/"manifest.json").read_text())
    model_file = report["winner"]["name"]+".joblib"
    for name in (model_file, "results.json", "data.csv", "split.csv"):
        if sha(root/name) != manifest[name]:
            raise ValueError("Snapshot changed")
    model = joblib.load(root/model_file)
    sample = pd.read_csv(root/"data.csv")[report["features"]].head()
    mlflow.sklearn.save_model(model, str(folder), signature=infer_signature(sample, model.predict(sample)),
        serialization_format="cloudpickle", pip_requirements=["scikit-learn=="+sklearn.__version__, "mlflow=="+mlflow.__version__])
    return dict(report=report, runtime=platform.python_version(), manifest=manifest,
                code=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip())


class Wandb:
    def publish(self, folder, metadata, visibility):
        if visibility != "organization":
            raise PermissionError("Only the existing synthetic collection is approved")
        import wandb
        api = wandb.Api(timeout=15)
        if not any(r.name=="Churn-Rehearsal-EUOM" and r.visibility==visibility for r in api.registries()):
            raise PermissionError("Registry visibility mismatch")
        with wandb.init(entity=PROJECT.split("/")[0], project=PROJECT.split("/")[1], job_type="synthetic-comparison",
                        settings=wandb.Settings(disable_git=True, save_code=False, disable_code=True, console="off")) as run:
            run.log(metadata["report"]["test"])
            metadata = dict(metadata, run=run.path, visibility=visibility, hashes=hashes(folder))
            artifact = wandb.Artifact("workspace-churn", type="model", metadata=metadata)
            artifact.add_dir(str(folder))
            version = run.log_artifact(artifact, aliases=[]).wait()
            receipt = dict(artifact=version.qualified_name, run=run.url, hashes=metadata["hashes"],
                           visibility=visibility, collection=COLLECTION, version=version.id)
            (folder.parent/"published.json").write_text(json.dumps(receipt))
            run.link_artifact(version, target_path=COLLECTION, aliases=["workspace-"+run.id])
            receipt["link"] = COLLECTION+":workspace-"+run.id
        linked = wandb.Api().artifact(receipt["link"])
        if linked.digest != version.digest:
            raise ValueError("Wrong linked artifact")
        return receipt

    def fetch(self, receipt, destination):
        import wandb
        if not re.fullmatch(PROJECT+r"/workspace-churn:v[0-9]+", receipt["artifact"]):
            raise PermissionError("Unexpected source")
        version = wandb.Api().artifact(receipt["artifact"])
        if version.id != receipt["version"]:
            raise ValueError("Wrong version")
        version.download(root=str(destination))
        verify(destination, receipt)
