import re
import httpx

base = "http://127.0.0.1:18180"


def signin():
    c = httpx.Client(base_url=base)
    assert c.get("/api/me").status_code == 401
    assert c.post("/api/login", json={"email": "other@example.test"}).status_code == 403
    assert c.post("/api/login", json={"email": "pilot@example.test"}).is_success
    inbox = "http://127.0.0.1:18025/api/v1/"
    msg = httpx.get(inbox+"messages").json()["messages"][0]["ID"]
    link = re.search(r"/auth/[\w-]+", httpx.get(inbox+"message/"+msg).json()["Text"])[0]
    assert c.get(link).is_redirect
    assert c.get(link).status_code == 403
    assert c.get("/api/me").json()["email"] == "pilot@example.test"
    return c


if __name__ == "__main__":
    assert signin().get("/app.js").is_success
    print("Private workspace, inbox, invite and single-use link verified")
