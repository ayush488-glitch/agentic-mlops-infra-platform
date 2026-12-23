from contextlib import closing
from pathlib import Path
import httpx

base = "http://127.0.0.1:18180"


def signin():
    client = httpx.Client(base_url=base, timeout=10)
    assert client.get("/api/me").status_code == 401
    password = Path(".local/workspace-password.txt").read_text().strip()
    login = client.post("/api/login", json={"password": password})
    login.raise_for_status()
    header = login.headers["set-cookie"].lower()
    assert (
        "httponly" in header
        and "samesite=strict" in header
        and "max-age=28800" in header
    )
    assert client.get("/api/me").json() == {"user": "owner"}
    return client


if __name__ == "__main__":
    with httpx.Client(base_url=base) as visitor:
        assert visitor.post("/api/predict", json=[]).status_code == 401
        assert visitor.get("/api/requests").status_code == 401
        assert visitor.get("/auth/old").status_code == 404
        assert (
            visitor.post("/api/login", json={"email": "pilot@example.test"}).status_code
            == 401
        )
        assert (
            visitor.post("/api/login", json={"password": "invalid"}).status_code == 401
        )
        assert (
            visitor.post(
                "/api/login", json={}, headers={"origin": "https://foreign.invalid"}
            ).status_code
            == 403
        )
    with closing(signin()) as client:
        assert client.get("/api/requests").is_success
        assert client.get("/app.js").is_success
        previous = client.cookies["workspace"]
        assert client.post("/api/logout", json={}).is_success
        assert client.get("/api/me").status_code == 401
        client.cookies.set("workspace", previous)
        assert client.get("/api/me").status_code == 401
    print(
        "Password, private routes, cross-origin denial, logout and session revocation verified"
    )
