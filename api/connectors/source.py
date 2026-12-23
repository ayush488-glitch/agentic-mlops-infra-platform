import json
import os
import subprocess
from typing import Protocol

import psycopg

TABLE = "rehearsal.subscriptions"
FIELDS = "subscriber_id,period,as_of,tenure,plan,sessions_14d,support_30d,late_payment,cancelled_at,churn"


class Source(Protocol):
    def read(self, table: str, limit: int, *, approved: bool, training: bool): ...


def tiger(*args):
    result = subprocess.run(["tiger", *args, "--skip-update-check", "--analytics=false", "--color=false"],
                            text=True, capture_output=True, timeout=30)
    if result.returncode:
        raise ConnectionError("Tiger CLI access unavailable")
    return result.stdout.strip()


class Tiger:
    def connection_string(self):
        service = next((s for s in json.loads(tiger("service", "list", "-o", "json"))
                        if s["name"] == "mlops-churn-rehearsal"), None)
        if not service:
            raise ConnectionError("No selected service")
        dsn = tiger("db", "connection-string", service["service_id"], "--with-password", "--read-only")
        return dsn

    def connect(self):
        dsn = os.environ.get("TIGER_READ_DSN") or self.connection_string()
        conn = psycopg.connect(dsn, sslmode="require", connect_timeout=10)
        conn.read_only = True
        return conn

    def read(self, table, limit, *, approved=False, training=False):
        if not approved or table != TABLE or not 0 < limit <= (9000 if training else 5):
            raise PermissionError("Check table, read consent and sample size")
        import pandas as pd
        with self.connect() as conn:
            if conn.execute("SHOW transaction_read_only").fetchone()[0] != "on":
                raise PermissionError("Read-only session required")
            result = conn.execute(f"SELECT {FIELDS} FROM rehearsal.subscriptions ORDER BY subscriber_id LIMIT %s", (limit,))
            return pd.DataFrame(result.fetchall(), columns=FIELDS.split(","))
