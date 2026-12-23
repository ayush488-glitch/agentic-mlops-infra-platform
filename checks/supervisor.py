from api.agents.graph import supervisor, plan


class Script:
    name = "isolated"
    def ask(self, prompt, request):
        return next(self.answers), 0


m = Script()
events = []
g = supervisor(m, events.append)
for replies, result in [(["WAIT","WAIT"], None), (["WAIT","training","CHECK","WAIT"],"WAIT"),
                        (["discovery","bad","ASK","ASK"],"ASK"), (["evaluation","BLOCK","bad","bad"],None)]:
    m.answers = iter(replies)
    out = g.invoke(dict(id=str(len(events)), goal="resume", evidence="lost", update="running"))
    assert out.get("final") == result and bool(out.get("paused")) == (result is None)
assert "question" in plan("predict churn", {})
assert "question" in plan("30 day inactivity", {})
assert plan("30-day cancellations", {"read":{"tool":"source"}})["steps"][0]["name"] == "read"
print("Isolated corrections, invalid replies and revised goal passed")
