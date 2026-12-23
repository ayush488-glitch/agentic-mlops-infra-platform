from typing import Protocol
from psycopg.types.json import Jsonb
from api.db.store import db, fingerprint, log


class Tool(Protocol):
    def submit(self, operation: str) -> dict: ...
    def lookup(self, operation: str) -> dict: ...


def execute(key, step, tool: Tool, cost=0):
    log(dict(request=key, step=step, attempt=True, cost=cost))
    with db() as c:
        plan, approval, allowance = c.execute(
            "SELECT plan,approval,allowance FROM requests WHERE id=%s FOR NO KEY UPDATE", (key,)).fetchone()
        op = fingerprint([key, step, plan])
        prior = c.execute("SELECT status,receipt FROM operations WHERE id=%s", (op,)).fetchone()
        if prior and prior[0] == "done":
            return prior[1]
        steps = [s["name"] for s in plan["steps"]]
        done = {r[0] for r in c.execute("SELECT step FROM operations WHERE request=%s AND status='done'", (key,))}
        if (approval != fingerprint(plan) or step not in steps or not set(steps[:steps.index(step)]) <= done
                or cost < 0 or (not prior and cost > allowance)):
            log(dict(request=key, step=step, permission="denied"))
            raise PermissionError("Check approval, prerequisites and allowance")
        if not prior:
            c.execute("UPDATE requests SET allowance=allowance-%s WHERE id=%s", (cost, key))
            c.execute("INSERT INTO operations VALUES(%s,%s,%s,%s,'pending',NULL)", (op, key, step, cost))
    try:
        receipt = tool.lookup(op) if prior else tool.submit(op)
        if receipt.get("id") != op or receipt.get("status") not in ("done", "running", "unknown", "failed"):
            raise ValueError("Invalid receipt")
    except Exception as exc:
        receipt = dict(id=op, status="unknown", error=type(exc).__name__)
    with db() as c:
        c.execute("UPDATE operations SET status=%s,receipt=%s WHERE id=%s AND status!='done'",
                  (receipt["status"], Jsonb(receipt), op))
    log(dict(request=key, step=step, operation=op, permission="allowed", receipt=receipt))
    return receipt
