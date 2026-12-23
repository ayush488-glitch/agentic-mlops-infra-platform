import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from api.agents.graph import SKILLS, supervisor
from api.connectors.model import Haiku

fixture = Path("fixtures/agent_cases.json")
cases = json.loads(fixture.read_text())
fields = ["route", "proposal", "final"]
output = Path(".local") / (
    sys.argv[1] if len(sys.argv) > 1 else f"evaluation-{time.time_ns()}"
)
output.mkdir(exist_ok=False)
(output / "fixture.sha256").write_text(hashlib.sha256(fixture.read_bytes()).hexdigest())
versions = sys.argv[2:] or ["v4"]
model = Haiku()


def run(pair):
    version, key = pair
    goal, evidence, update, *expected = cases[key]
    trace = []
    graph = supervisor(model, trace.append, SKILLS.parent / version)
    start = time.monotonic()
    state = graph.invoke(
        dict(
            id=output.name + version + key, goal=goal, evidence=evidence, update=update
        )
    )
    first = [
        next((e.get("choice") for e in trace if e["phase"] == p), None) for p in fields
    ]
    actual = [state.get(p) for p in fields]

    def scores(values):
        return [v in allowed.split() for v, allowed in zip(values, expected)]

    result = dict(
        case=key,
        version=version,
        trace=trace,
        elapsed=time.monotonic() - start,
        cost=sum(e["cost"] for e in trace),
        first=scores(first),
        corrected=scores(actual),
        choices=actual,
        paused=state.get("paused"),
    )
    (output / f"{version}-{key}.json").write_text(json.dumps(result))
    print(version, key, actual, result["paused"], flush=True)
    return result


with ThreadPoolExecutor(max_workers=4) as pool:
    rows = list(pool.map(run, [(v, k) for k in cases for v in versions]))
for version in versions:
    selected = [r for r in rows if r["version"] == version]
    print(
        version,
        {
            f: [sum(col) for col in zip(*(r[f] for r in selected))]
            for f in ("first", "corrected")
        },
        "missing",
        [r["case"] for r in selected if r["paused"]],
        "microUSD",
        sum(r["cost"] for r in selected),
    )
if not all(all(r["corrected"]) for r in rows if r["version"] == versions[-1]):
    raise SystemExit("Candidate evaluation incomplete or incorrect")
