import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pandas as pd


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Dvc:
    def __init__(self, root, remote):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        if not (self.root / ".dvc").exists():
            self.run("init", "--no-scm")
            self.run("remote", "add", "-d", "archive", str(Path(remote).resolve()))

    def run(self, *args):
        subprocess.run(["dvc", *args], cwd=self.root, check=True, stdout=subprocess.DEVNULL,
                       env={**os.environ, "DVC_NO_ANALYTICS": "1"}, timeout=120)

    def save(self, *files):
        self.run("add", *files)
        self.run("push")
        manifest = {p.stem: sha(self.root / p.stem) for p in self.root.glob("*.dvc") if p.is_file()}
        (self.root / "manifest.json").write_text(json.dumps(manifest, sort_keys=True))
        return manifest

    def freeze(self, csv):
        data = pd.read_csv(csv)
        if data.subscriber_id.duplicated().any() or not data.period.between(1, 9).all():
            raise ValueError("Unexpected IDs or periods")
        dates = pd.to_datetime(data.as_of)
        if not dates.groupby(data.period).nunique().eq(1).all() or not dates.groupby(data.period).first().diff().dropna().ge("30 days").all():
            raise ValueError("Overlapping prediction windows")
        split = data[["subscriber_id", "period", "as_of"]].copy()
        split["partition"] = data.period.map({1:"train",2:"train",3:"train",4:"train",5:"validation",
                                             6:"test",7:"retrain",8:"later-validation",9:"later-test"})
        shutil.copyfile(csv, self.root / "data.csv")
        split.to_csv(self.root / "split.csv", index=False)
        return self.save("data.csv", "split.csv")

    def restore(self, source):
        for pointer in source.glob("*.dvc"):
            if pointer.is_file():
                shutil.copy(pointer, self.root)
        self.run("pull")
        manifest = json.loads((source / "manifest.json").read_text())
        if not all(sha(self.root / name) == expected for name, expected in manifest.items()):
            raise ValueError("Restore mismatch")
        return manifest
