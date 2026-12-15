from unittest.mock import patch
from api.connectors.source import Tiger, TABLE
from api.registry.access import readiness
import psycopg

source = Tiger()
for table, limit, consent in [(TABLE, 6, True), ("other", 1, True), (TABLE, 1, False)]:
    try:
        source.read(table, limit, approved=consent)
        raise AssertionError("Unauthorized read")
    except PermissionError:
        pass
with patch("api.connectors.source.tiger", return_value="[]"):
    try:
        source.connect()
        raise AssertionError("Missing service")
    except ConnectionError:
        pass
print(readiness(), flush=True)
with source.connect() as conn:
    try:
        conn.execute("UPDATE rehearsal.subscriptions SET tenure=tenure WHERE false")
        raise AssertionError("Unexpected write")
    except psycopg.Error as exc:
        assert exc.sqlstate in ("25006", "42501")
        print("Write denied", exc.sqlstate)
        conn.rollback()
assert len(source.read(TABLE, 5, approved=True)) == 5
data = source.read(TABLE, 9000, approved=True, training=True)
assert len(data) == data.subscriber_id.nunique() == 9000 and data.churn.sum() == 2535
data.to_csv(".local/source.csv", index=False)
print("Verified", len(data), "unique records through", data.as_of.max())
