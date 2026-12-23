from pathlib import Path
import json
from api.ml.retrain import retrain, recommend

root = Path(".local")
live = (root/"active.json").read_bytes()
report = json.loads((root/"monitor.json").read_text())
for allowance, unknown, reason in [(0,0,PermissionError), (1,1,ValueError)]:
    try:
        retrain(root, dict(report, outcomes={"unknown":unknown}), allowance=allowance)
        raise AssertionError()
    except reason:
        pass
result = retrain(root, report, allowance=1)
assert result["decision"] == "request release approval" and not result["promoted"]
assert recommend([dict(current=r["new"], new=r["current"]) for r in result["rounds"]]) == "retain current"
assert (root/"active.json").read_bytes() == live
(root/"retrain.json").write_text(json.dumps(result))
print(result)
