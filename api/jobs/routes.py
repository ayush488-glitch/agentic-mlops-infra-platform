import re
from fastapi import APIRouter, BackgroundTasks, HTTPException

from api.agents.graph import arrange, plan, supervisor, SKILLS
from api.connectors.model import Haiku
from api.connectors.source import Tiger
from api.db.store import approve, create, db, init, log, read
from api.jobs.execute import execute
from api.jobs.stages import CATALOG, DEPENDENCIES, Steps, Operation
from api.registry.models import Wandb
from api.serving.local import MLflow

router = APIRouter()


@router.get("/api/requests")
def requests():
    init()
    with db() as c:
        return [
            row[0]
            for row in c.execute(
                "SELECT request FROM events WHERE data->>'step'='created' AND request IN (SELECT id FROM requests WHERE plan ? 'goal') ORDER BY seq DESC LIMIT 30"
            )
        ]


@router.get("/api/requests/{key}")
def current(key: str):
    if not re.fullmatch("[a-f0-9]{32}", key):
        raise HTTPException(404)
    try:
        return read(key)
    except TypeError:
        raise HTTPException(404)


@router.post("/api/requests")
def new(body: dict):
    init()
    goal = str(body.get("goal", ""))[:500]
    if not re.search(r"cancel|churn|inactiv|lapse", goal, re.I):
        raise HTTPException(
            422, "The synthetic source supports subscription cancellation only."
        )
    capabilities = {
        name: dict(
            tool=tool,
            result=result,
            trigger="After " + CATALOG[i - 1][0] if i else "On approval",
            role="discovery"
            if i < 2
            else "training"
            if i in (2, 3, 4, 11)
            else "evaluation",
        )
        for i, (name, tool, result) in enumerate(CATALOG)
    }
    proposal = plan(goal, capabilities)
    if "question" not in proposal and not re.search("cancel", goal, re.I):
        raise HTTPException(422, "Specify cancellation and a 30-day window.")
    # Do not forward free text, credentials or database fields to a model.
    proposal.update(
        goal="30-day cancellation"
        if "steps" in proposal
        else "Clarify subscription goal",
        source="rehearsal.subscriptions",
        capacity=150,
    )
    if "steps" not in proposal:
        return read(create(proposal))
    from psycopg.types.json import Jsonb

    key = create(dict(goal=proposal["goal"], question="Preparing the plan"))
    ordered = arrange(Haiku(), key, proposal["steps"], DEPENDENCIES, log)
    if not ordered:
        log(dict(request=key, step="plan", paused="Plan unavailable"))
        raise HTTPException(503, "Could not verify a plan. No tools ran.")
    proposal["steps"] = ordered
    with db() as c:
        c.execute("UPDATE requests SET plan=%s WHERE id=%s", (Jsonb(proposal), key))
    return read(key)


def work(key):
    with db() as lock:
        if not lock.execute(
            "SELECT pg_try_advisory_lock(hashtext(%s))", (key,)
        ).fetchone()[0]:
            return
        try:
            stages = Steps(key, Tiger(), Wandb(), MLflow())
            graph = supervisor(Haiku(require_approval=True), log, SKILLS.parent / "v4")
            for step in read(key)["plan"]["steps"]:
                snapshot = read(key)
                if snapshot["approval"] != snapshot["digest"]:
                    return
                name = step["name"]
                prior = snapshot["operations"].get(name)
                if prior and prior["status"] == "done":
                    continue
                if not prior:
                    evidence = {}
                    for stage, details in snapshot["operations"].items():
                        result = details["receipt"]["result"]
                        evidence[stage] = {
                            k: v
                            for k, v in result.items()
                            if k
                            not in (
                                "candidates",
                                "run",
                                "sha256",
                                "inputs",
                                "p_values",
                                "rounds",
                            )
                        }
                    evidence["input_contract"] = (
                        "At snapshot only: tenure, plan, sessions_14d, support_30d, late_payment. Exclude future cancellation date, churn label, ID, period and date. Mature binary outcome. Time split before fit."
                    )
                    evidence["permission"] = (
                        "Approved synthetic read, existing registry download, fixed local compute, one retraining comparison. No publishing, switching or paid jobs."
                    )
                    state = graph.invoke(
                        dict(
                            id=key,
                            step=name,
                            ref=snapshot["digest"],
                            owner=step["role"],
                            goal=f"{name}: {step['result']}. Local synthetic cancellation prediction, 30 days.",
                            evidence=evidence,
                            update="No permission change. Check the stated operation only.",
                            actions=["RUN", "WAIT", "BLOCK"],
                        )
                    )
                    if state.get("final") != "RUN":
                        log(
                            dict(
                                request=key,
                                step=name,
                                paused=state.get("paused", state.get("final")),
                            )
                        )
                        return
                result = execute(key, name, Operation(stages, name))
                if result["status"] != "done":
                    return
            log(dict(request=key, step="finished"))
        except Exception as exc:
            log(dict(request=key, step="worker", paused=type(exc).__name__))
        finally:
            lock.execute("SELECT pg_advisory_unlock(hashtext(%s))", (key,))


@router.post("/api/requests/{key}")
def permission(key: str, body: dict, tasks: BackgroundTasks):
    item = current(key)
    if body.get("revoke") is True:
        approve(key, None)
    elif (
        body.get("digest") == item["digest"]
        and body.get("consent") is True
        and "steps" in item["plan"]
    ):
        approve(key, item["digest"])
        tasks.add_task(work, key)
    else:
        raise HTTPException(403)
    return read(key)


@router.get("/api/requests/{key}/report")
def measurements(key: str):
    from api.jobs.report import report

    return report(current(key))
