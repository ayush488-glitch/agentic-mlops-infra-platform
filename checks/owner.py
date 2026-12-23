"""Test HTTPS cookies, expiry, rotation and throttling in a private DB transaction."""

from contextlib import nullcontext
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ["WORKSPACE_ORIGIN"] = "https://pilot.example.test"
from fastapi.testclient import TestClient
from api import auth
from api.main import app

with TemporaryDirectory() as temp, auth.db() as conn:
    conn.execute(
        "CREATE TEMP TABLE owner_sessions(token_hash text PRIMARY KEY, expires timestamptz NOT NULL)"
    )
    conn.execute(
        "CREATE TEMP TABLE owner_attempts(attempted timestamptz NOT NULL DEFAULT now())"
    )
    path = Path(temp) / "verifier"
    original = auth.verifier.read_bytes()
    path.write_bytes(original)
    with (
        patch.object(auth, "verifier", path),
        patch.object(auth, "db", lambda: nullcontext(conn)),
        TestClient(app, base_url=auth.origin) as c,
    ):
        password = Path(".local/workspace-password.txt").read_text().strip()
        result = c.post("/api/login", json={"password": password})
        assert result.is_success and "__Host-workspace=" in result.headers["set-cookie"]
        assert "Secure" in result.headers["set-cookie"]
        assert c.get("/api/me").is_success
        path.write_bytes(os.urandom(80))
        assert c.get("/api/me").status_code == 401
        path.write_bytes(original)
        conn.execute(
            "UPDATE pg_temp.owner_sessions SET expires=now()-interval '1 second'"
        )
        assert c.get("/api/me").status_code == 401
        for _ in range(6):
            assert c.post("/api/login", json={"password": "wrong"}).status_code == 401
        assert c.post("/api/login", json={"password": password}).status_code == 429
        conn.execute(
            "UPDATE pg_temp.owner_attempts SET attempted=now()-interval '2 minutes'"
        )
        assert c.post("/api/login", json={"password": password}).is_success
    conn.rollback()
print("Isolated HTTPS cookies, rotation, expiry, cooldown and recovery passed")
