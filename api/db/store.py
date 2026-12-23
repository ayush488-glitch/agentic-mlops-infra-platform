import hashlib
import json
import uuid
from psycopg.types.json import Jsonb
from api.db.connection import db


def init():
    with db() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS requests(
          id text PRIMARY KEY, plan jsonb NOT NULL, approval text, allowance int DEFAULT 0);
        CREATE TABLE IF NOT EXISTS events(
          seq bigserial PRIMARY KEY, request text REFERENCES requests, at timestamptz DEFAULT now(), data jsonb);
        CREATE TABLE IF NOT EXISTS operations(
          id text PRIMARY KEY, request text REFERENCES requests, step text, cost int, status text, receipt jsonb);
        """)


def fingerprint(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()


def create(plan):
    key = uuid.uuid4().hex
    with db() as c:
        c.execute("INSERT INTO requests(id,plan) VALUES(%s,%s)", (key, Jsonb(plan)))
    log({"request": key, "step": "created", "plan": fingerprint(plan)})
    return key


def log(event):
    with db() as c:
        c.execute("INSERT INTO events(request,data) VALUES(%s,%s)", (event["request"], Jsonb(event)))


def approve(key, digest, allowance=0):
    with db() as c:
        plan = c.execute("SELECT plan FROM requests WHERE id=%s FOR UPDATE", (key,)).fetchone()[0]
        if digest and (digest != fingerprint(plan) or "question" in plan):
            raise PermissionError("Plan changed or incomplete")
        c.execute("UPDATE requests SET approval=%s, allowance=%s WHERE id=%s", (digest, allowance, key))
    log(dict(request=key, step="permission", approval=digest, allowance=allowance))


def read(key):
    with db() as c:
        plan, approval = c.execute("SELECT plan,approval FROM requests WHERE id=%s", (key,)).fetchone()
        events = c.execute("SELECT at,data FROM events WHERE request=%s ORDER BY seq", (key,)).fetchall()
        ops = c.execute("SELECT step,status,receipt FROM operations WHERE request=%s ORDER BY step", (key,)).fetchall()
    return dict(id=key, plan=plan, approval=approval, digest=fingerprint(plan),
                events=[dict(data, at=str(at)) for at, data in events],
                operations={step: dict(status=status, receipt=receipt) for step, status, receipt in ops})
