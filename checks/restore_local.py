"""Exercise restore logic on known local inputs without claiming hosted proof."""

from tempfile import TemporaryDirectory
import json
import shutil
from pathlib import Path
from pilot import gate, restore, sha

base = Path(".local")
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for folder in ("download", "snapshot"):
        shutil.copytree(
            base / folder, root / folder, ignore=shutil.ignore_patterns(".dvc")
        )
    shutil.copyfile(base / "registration.json", root / "registration.json")
    hashes = {str(p.relative_to(root)): sha(p) for p in root.rglob("*") if p.is_file()}
    version = json.loads((root / "registration.json").read_text())["artifact"]
    source = hashes["snapshot/data.csv"]
    print(
        "Local transformed rows and 1,000 predictions matched",
        restore(root, hashes, source, version),
    )
    (root / "snapshot/split.csv").write_text("damaged")
    try:
        restore(root, hashes, source, version)
    except ValueError as exc:
        assert "split.csv" in str(exc)
    else:
        raise AssertionError("Accepted damaged split")
    (root / "receipt.json").write_text("{}")
    try:
        gate(root, "0" * 64, "https://localhost", "invalid", source)
    except ValueError as exc:
        assert "receipt.json" in str(exc)
    else:
        raise AssertionError("Accepted untrusted evidence")
    print("Rejected altered split and untrusted pilot receipt")
