from api.agents.graph import supervisor, plan


class Script:
    name = "isolated"

    def ask(self, prompt, request):
        return next(self.answers), 0


m = Script()
events = []
g = supervisor(m, events.append)
for replies, result in [
    (["WAIT", "WAIT"], None),
    (["WAIT", "training", "CHECK", "WAIT"], "WAIT"),
    (["discovery", "bad", "ASK", "ASK"], "ASK"),
    (["evaluation", "BLOCK", "bad", "bad"], None),
]:
    m.answers = iter(replies)
    out = g.invoke(
        dict(id=str(len(events)), goal="resume", evidence="lost", update="running")
    )
    assert out.get("final") == result and bool(out.get("paused")) == (result is None)
assert "question" in plan("predict churn", {})
assert "question" in plan("30 day inactivity", {})
assert (
    plan("30-day cancellations", {"read": {"tool": "source"}})["steps"][0]["name"]
    == "read"
)
print("Isolated corrections, invalid replies and revised goal passed")
from api.agents.graph import arrange

m.answers = iter(['["fit","version"]', '["version","fit"]'])
steps = arrange(
    m,
    "ordering",
    [{"name": "fit"}, {"name": "version"}],
    {"fit": ["version"], "version": []},
    events.append,
)
assert steps[0]["name"] == "version" and events[-1]["attempt"] == 2
m.answers = iter(["training", "discovery", "WAIT", "RUN", "RUN"])
out = g.invoke(
    dict(
        id="restricted",
        goal="read",
        owner="discovery",
        evidence={},
        actions=["RUN", "WAIT", "BLOCK"],
    )
)
assert out["route"] == "discovery" and out["proposal"] == "WAIT"
assert out["paused"] == "invalid final" and "final" not in out
