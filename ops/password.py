"""Generate a private owner password and a separate verifier for Compose."""

import argparse
import hashlib
import os
from pathlib import Path
import secrets
import tempfile


def write(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(content)
    os.replace(stream.name, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rotate", action="store_true")
    args = parser.parse_args()
    root = Path(".local")
    root.mkdir(mode=0o700, exist_ok=True)
    credential = root / "workspace-password.txt"
    verifier = root / "workspace-verifier"
    if not args.rotate and (credential.exists() or verifier.exists()):
        raise SystemExit("Owner already configured. Use --rotate for a new password.")
    password = secrets.token_urlsafe(24).encode()
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password, salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024**2)
    write(credential, password + b"\n")
    write(verifier, salt + key)
    print("Owner password saved in", credential.resolve())
