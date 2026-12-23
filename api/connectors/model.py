import json
import uuid
from api.db.connection import db

# Includes the rehearsal ledger, pre-migration usage and unresolved reservations.
OPENING_MICRO_USD = 696086 + 95083 + 182488


class Haiku:
    name = "claude-haiku-4-5-20251001"

    def __init__(self, ceiling=5_000_000, require_approval=False):
        import anthropic

        self.require_approval = require_approval
        self.client = anthropic.Anthropic(max_retries=0, timeout=40)
        self.ceiling = min(5_000_000, ceiling)

    def ask(self, prompt, request):
        key = uuid.uuid4().hex
        reserve = len(json.dumps(prompt).encode()) * 2 + 2000 + 5 * 350
        with db() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(483044)")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS calls(id text PRIMARY KEY, request text, cost bigint, confirmed bool)"
            )
            if self.require_approval:
                from api.db.store import fingerprint

                row = conn.execute(
                    "SELECT plan, approval FROM requests WHERE id=%s FOR UPDATE",
                    (request,),
                ).fetchone()
                if not row or row[1] != fingerprint(row[0]):
                    raise PermissionError("Plan approval required")
            if conn.execute(
                "SELECT 1 FROM calls WHERE request=%s AND NOT confirmed", (request,)
            ).fetchone():
                raise PermissionError("Resolve outstanding model call before retry")
            spent = (
                OPENING_MICRO_USD
                + conn.execute("SELECT coalesce(sum(cost),0) FROM calls").fetchone()[0]
            )
            if spent + reserve > self.ceiling:
                raise PermissionError("Allowance exhausted")
            conn.execute(
                "INSERT INTO calls VALUES (%s,%s,%s,false)", (key, request, reserve)
            )
        result = self.client.messages.create(
            model=self.name,
            max_tokens=350,
            messages=[{"role": "user", "content": prompt}],
        )
        self.usage = dict(
            input_tokens=result.usage.input_tokens,
            output_tokens=result.usage.output_tokens,
        )
        cost = result.usage.input_tokens + 5 * result.usage.output_tokens
        with db() as conn:
            conn.execute(
                "UPDATE calls SET cost=%s,confirmed=true WHERE id=%s", (cost, key)
            )
        return result.content[0].text, cost
