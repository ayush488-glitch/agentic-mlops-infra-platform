from pathlib import Path
from tempfile import TemporaryDirectory
from api.storage.snapshot import Dvc

root = Path(".local")
archive = Dvc(root/"snapshot", root/"archive")
manifest = archive.freeze(root/"source.csv")
with TemporaryDirectory() as tmp:
    assert Dvc(tmp, root/"archive").restore(archive.root) == manifest
print("Clean local DVC restore", manifest)
