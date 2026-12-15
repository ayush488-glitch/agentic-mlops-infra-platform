import json
import sqlite3
import uuid
from pathlib import Path


class Haiku:
    name = "claude-haiku-4-5-20251001"

    def __init__(self, ledger=Path(".local/calls.sqlite"), ceiling=5_000_000):
        import anthropic
        self.client = anthropic.Anthropic(max_retries=0, timeout=40)
        self.ledger, self.ceiling = ledger, min(5_000_000, ceiling)

    def ask(self, prompt, request):
        key = uuid.uuid4().hex
        # Microdollars. Retain the reservation on any uncertain outcome.
        reserve = len(json.dumps(prompt).encode()) * 2 + 2000 + 5 * 350
        with sqlite3.connect(self.ledger) as db:
            db.execute("CREATE TABLE IF NOT EXISTS calls(id TEXT PRIMARY KEY, request TEXT, cost INTEGER, confirmed INTEGER)")
            db.execute("BEGIN IMMEDIATE")
            spent = 696086 + db.execute("SELECT coalesce(sum(cost),0) FROM calls").fetchone()[0]
            if spent + reserve > self.ceiling:
                raise PermissionError("Allowance exhausted")
            db.execute("INSERT INTO calls VALUES (?,?,?,0)", (key, request, reserve))
        result = self.client.messages.create(model=self.name, max_tokens=350, temperature=0,
                                             messages=[{"role": "user", "content": prompt}])
        cost = result.usage.input_tokens + 5 * result.usage.output_tokens
        with sqlite3.connect(self.ledger) as db:
            db.execute("UPDATE calls SET cost=?,confirmed=1 WHERE id=?", (cost, key))
        return result.content[0].text, cost
