"""Kill a real worker between acceptance and its local receipt transaction."""

import os
import signal
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from api.db.store import init, create, approve, fingerprint, read
from api.jobs.execute import execute


class Receiver:
    status = "unknown"

    def __init__(self, journal):
        self.journal = Path(journal)

    def submit(self, op):
        with self.journal.open("a") as stream:
            print(op, file=stream, flush=True)
            os.fsync(stream.fileno())
        os.kill(os.getpid(), signal.SIGKILL)

    def lookup(self, op):
        assert self.journal.read_text().splitlines() == [op]
        return dict(id=op, status=self.status)


def check(journal):
    init()
    plan = {"steps": [{"name": "fit"}]}
    key = create(plan)
    tool = Receiver(journal)
    for permission in (None, fingerprint(plan)):
        approve(key, permission)
        try:
            execute(key, "fit", tool, 1)
        except PermissionError:
            continue
        raise AssertionError("Unapproved operation")
    approve(key, fingerprint(plan), 1)
    worker = subprocess.run([sys.executable, __file__, key, str(journal)], timeout=15)
    assert worker.returncode == -signal.SIGKILL
    assert read(key)["operations"]["fit"]["status"] == "pending"
    for status in ["unknown", "running", "done", "done"]:
        tool.status = status
        assert execute(key, "fit", tool, 1)["status"] == status
    assert len(journal.read_text().splitlines()) == 1
    print(
        "SIGKILL after test receiver acceptance, one submission, recovered by original ID"
    )


if __name__ == "__main__":
    if len(sys.argv) == 3:
        execute(sys.argv[1], "fit", Receiver(sys.argv[2]), 1)
    else:
        with TemporaryDirectory() as root:
            check(Path(root) / "accepted")
