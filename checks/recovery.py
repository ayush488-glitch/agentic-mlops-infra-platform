from api.db.store import init, create, approve, fingerprint, read
from api.jobs.execute import execute


class Receiver:
    calls = 0
    status = "unknown"
    def submit(self, op):
        self.calls += 1
        self.id = op
        raise SystemExit("worker killed after acceptance")

    def lookup(self, op):
        assert op == self.id
        return dict(id=op, status=self.status)


init()
plan = {"steps": [{"name": "fit"}]}
key = create(plan)
tool = Receiver()
for permission in (None, fingerprint(plan)):
    approve(key, permission)
    try:
        execute(key, "fit", tool, 1)
        raise AssertionError()
    except PermissionError:
        pass
approve(key, fingerprint(plan), 1)
try:
    execute(key, "fit", tool, 1)
except SystemExit:
    pass
assert read(key)["operations"]["fit"]["status"] == "pending"
for status in ["unknown", "running", "done", "done"]:
    tool.status = status
    assert execute(key, "fit", tool, 1)["status"] == status
assert tool.calls == 1
print("Persisted before crash, one submission, recovered by original ID")
