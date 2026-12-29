"""Opt-in local monitoring. The application process owns the timer."""
import asyncio
from datetime import date
from urllib.parse import urlsplit
from contextlib import asynccontextmanager, suppress
import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from . import history, governance, correspondence
from .history import database, local
from .scan import public, scan
from .compare import coverage

router = APIRouter(prefix="/projects", dependencies=[Depends(local)])
slot = asyncio.Lock()


def setup(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY, name TEXT, url TEXT UNIQUE, days INTEGER DEFAULT 0,
            due INTEGER, last INTEGER, status TEXT DEFAULT 'new');
        CREATE TABLE IF NOT EXISTS visits (
            project TEXT, snapshot TEXT PRIMARY KEY,
            FOREIGN KEY(project) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY(snapshot) REFERENCES snapshots(id) ON DELETE CASCADE);
        CREATE INDEX IF NOT EXISTS visits_project ON visits(project);
        CREATE TABLE IF NOT EXISTS choices (
            id TEXT PRIMARY KEY, host TEXT, started TEXT, body BLOB);
    """)
    governance.tables(db)
    correspondence.tables(db)


@router.post("/clients")
def new_client(data: governance.Client):
    with database() as db:
        setup(db)
        return governance.profile(db, data)


@router.put("/clients/{client}")
def edit_client(client: str, data: governance.Client):
    with database() as db:
        setup(db)
        return governance.profile(db, data, client)


@router.delete("/clients/{client}")
def remove_client(client: str):
    with database() as db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM grants WHERE client=? UNION ALL SELECT 1 FROM evidence_scope WHERE client=?",
                      (client, client)).fetchone():
            raise HTTPException(409, "client_locked")
        if not db.execute("DELETE FROM clients WHERE id=?", (client,)).rowcount:
            raise HTTPException(404)
    return {"removed": True}


@router.put("/{key}/grant")
def set_grant(key: str, data: governance.Grant):
    with database() as db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM projects WHERE id=?", (key,)).fetchone():
            raise HTTPException(404)
        return governance.grant(db, key, data)


class Site(BaseModel):
    client: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    name: str = Field(min_length=1, max_length=80)
    url: str = Field(max_length=2048)


class Schedule(BaseModel):
    days: Literal[0, 1, 7, 30]


class FirstReview(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    url: str = Field(max_length=2048)
    reference: str = Field(min_length=1, max_length=120)
    start: date
    end: date
    confirmed: bool = Field(strict=True)


@router.post("/first-review")
async def first_review(data: FirstReview):
    """Save a client and an active grant together. Only /run can visit the page."""
    if not data.confirmed or not data.reference.strip() or data.start > data.end:
        raise HTTPException(422, "invalid_grant")
    if not data.start <= date.today() <= data.end:
        raise HTTPException(422, "grant_inactive")
    url = data.url.strip()
    if not data.name.strip() or "?" in url or "#" in url or not await public(url):
        raise HTTPException(422)
    key = secrets.token_hex(16)
    with database() as db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        client = governance.profile(db, governance.Client(name=data.name))["id"]
        if not db.execute("INSERT OR IGNORE INTO projects(id,name,url) VALUES(?,?,?)",
                          (key, urlsplit(url).hostname[:80], url)).rowcount:
            raise HTTPException(409)
        governance.grant(db, key, governance.Grant(client=client, reference=data.reference,
                                                   start=data.start, end=data.end, enabled=True))
    return {"id": key}


@router.post("")
async def create(site: Site):
    url = site.url.strip()
    if not site.name.strip() or "?" in url or "#" in url or not await public(url):
        raise HTTPException(422)
    key = secrets.token_hex(16)
    with database() as db:
        setup(db)
        if not db.execute("INSERT OR IGNORE INTO projects(id,name,url) VALUES(?,?,?)",
                          (key, site.name.strip(), url)).rowcount:
            raise HTTPException(409)
        if site.client:
            if not db.execute("SELECT 1 FROM clients WHERE id=?", (site.client,)).fetchone():
                raise HTTPException(422)
            db.execute("INSERT INTO grants VALUES(?,?,?,?,?,0)", (key, site.client, "", "", ""))
    return {"id": key}


def summarize(db, visits):
    """Bound chart reads and never send policy bodies to the dashboard."""
    recent = []
    for visit in visits[:8]:
        report = history.read(db, visit["id"])
        visit.update(hosts=len({r["host"] for r in report["third_party_attempts"]}),
                     cookies=len(report["cookies"]))
        if len(recent) < 2:
            recent.append(report)
    if not recent:
        return False, 0
    pending = sum(row["status"] not in ("有相关表述", "无法验证")
                  for row in recent[0].get("comparison", {}).get("rows", []))
    if len(recent) < 2:
        return False, pending

    def footprint(report):
        policy = report["policy"]
        return (report["final_host"], policy.get("source"), policy.get("text"),
                {r["host"] for r in report["third_party_attempts"]},
                {(c["name"], c["domain"], c["secure"], c["httpOnly"], c["sameSite"])
                 for c in report["cookies"]})

    return footprint(recent[0]) != footprint(recent[1]), pending


@router.get("")
def overview():
    if not history.DB.exists():
        return dict(sites=[], choices=[])
    with database() as db:
        setup(db)
        sites = []
        for key, name, url, days, due, last, status in db.execute(
                "SELECT * FROM projects ORDER BY name"):
            visits = [dict(id=k, started=s, host=h) for k, s, h in db.execute(
                """SELECT id,started,host FROM snapshots JOIN visits ON id=snapshot
                   WHERE project=? ORDER BY started DESC,id DESC""", (key,))]
            changed, pending = summarize(db, visits)
            latest = history.read(db, visits[0]["id"]) if visits else {}
            alerts = sum(r["status"] == "潜在差异，需核实" for r in latest.get("comparison", {}).get("rows", []))
            policy = latest.get("policy", {})
            gap = coverage(policy) != "extracted" or bool(latest.get("partial"))
            sites.append(dict(grant=governance.authorization(db, key), alerts=alerts, gap=gap, changed=changed, pending=pending, id=key, name=name, url=url, days=days, due=due, last=last,
                              status=status, visits=visits))
        choices = [dict(id=k, host=h, started=s) for k, h, s in db.execute(
            "SELECT id,host,started FROM choices ORDER BY started DESC")]
        clients = governance.profiles(db)
        reminders = correspondence.reminders(db)
        independent, recent = governance.independent_work(db)
    return dict(sites=sites, choices=choices, clients=clients, reminders=reminders,
                independent=independent, recent=recent)


@router.put("/{key}")
def schedule(key: str, settings: Schedule):
    days = settings.days
    with database() as db:
        setup(db)
        if not db.execute("UPDATE projects SET days=?,due=? WHERE id=?",
                          (days, int(time.time())+days*86400 if days else None, key)).rowcount:
            raise HTTPException(404)
    return {"days": days}


@router.delete("/{key}")
def remove(key: str):
    with database() as db:
        setup(db)
        if not db.execute("DELETE FROM projects WHERE id=?", (key,)).rowcount:
            raise HTTPException(404)
    return {"removed": True}


class GuidedCheck(BaseModel, extra="forbid"):
    client: str = Field(pattern=r"^[a-f0-9]{32}$")
    jurisdictions: list[Literal["AU", "EU", "CN"]] = Field(max_length=3)


async def check(key, automatic=False, *, guided: GuidedCheck | None = None):
    from .app import finish
    if slot.locked():
        raise HTTPException(429)
    async with slot:
        now = int(time.time())
        with database() as db:
            setup(db)
            if automatic and not db.execute(
                    "UPDATE projects SET due=?+86400*days WHERE id=? AND days>0 AND due<=?",
                    (now, key, now)).rowcount:
                return
            row = db.execute("SELECT url FROM projects WHERE id=?", (key,)).fetchone()
            if not row:
                raise HTTPException(404)
            grant = governance.authorization(db, key)
            if guided and (not grant or grant["client"] != guided.client):
                raise HTTPException(409, "authorization_changed")
            if grant and grant["state"] != "active":
                if automatic:
                    return
                raise HTTPException(403, "grant_inactive")
        try:
            visit = scan(row[0], restrict_origin=True) if grant else scan(row[0])
            regions = guided.jurisdictions if guided else ["AU", "EU", "CN"]
            report = finish(await asyncio.wait_for(visit, 65), regions)
            if grant:
                report["engagement"] = dict(project=key, url=row[0], **grant)
            raw = json.dumps(report, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
            digest = hashlib.sha256(raw).hexdigest()
        except Exception as exc:
            from .access import reason
            with database() as db:
                db.execute("UPDATE projects SET status='failed',last=? WHERE id=?", (now, key))
            raise HTTPException(502, reason(exc)) from None
        with database() as db:
            if not db.execute("UPDATE projects SET status='ok',last=? WHERE id=?", (now, key)).rowcount:
                raise HTTPException(404)
            db.execute("INSERT OR IGNORE INTO snapshots VALUES(?,?,?,?,?)",
                       (digest, report["started_utc"], "web", report["final_host"], raw))
            if governance.authorization(db, key) != grant:
                raise HTTPException(409, "authorization_changed")
            db.execute("INSERT OR IGNORE INTO visits VALUES(?,?)", (key, digest))
            if grant:
                db.execute("""INSERT OR IGNORE INTO evidence_scope SELECT ?,id,?,name,url FROM projects WHERE id=?""",
                           (digest, grant["client"], key))
        return {"id": digest}


@router.post("/{key}/run")
async def manual(key: str, guided: GuidedCheck | None = None):
    return await check(key, guided=guided)


async def tick():
    if not history.DB.exists() or slot.locked():
        return
    with database() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='projects'").fetchone():
            return
        row = db.execute("SELECT id FROM projects WHERE days>0 AND due<=? ORDER BY due LIMIT 1",
                         (int(time.time()),)).fetchone()
    if row:
        await check(row[0], automatic=True)


async def monitor():
    while True:
        await asyncio.sleep(30)
        try:
            await tick()
        except Exception:
            logging.warning("Local scheduled review unavailable. Check project status.")


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(monitor())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


def stamp(url, report):
    payload = json.dumps([url, report], sort_keys=True, separators=(",", ":")).encode()
    return hmac.digest(history.KEY, payload, "sha256").hex()


class Pair(BaseModel):
    url: str = Field(max_length=2048)
    runs: dict
    stamps: dict[str, str]


@router.post("/choices")
def save_pair(pair: Pair):
    if set(pair.runs) != {"reject", "accept"}:
        raise HTTPException(422)
    for choice, report in pair.runs.items():
        if not hmac.compare_digest(stamp(pair.url, report).encode(), pair.stamps.get(choice, "").encode()):
            raise HTTPException(409)
        if report["manual_choice"] != choice:
            raise HTTPException(422)
    hosts = {r["after"]["host"] for r in pair.runs.values()}
    if len(hosts) != 1:
        raise HTTPException(422)
    raw = json.dumps(pair.runs, sort_keys=True).encode()
    key = hashlib.sha256(raw).hexdigest()
    with database() as db:
        setup(db)
        db.execute("INSERT OR IGNORE INTO choices VALUES(?,?,?,?)",
                   (key, hosts.pop(), max(r["after"]["utc"] for r in pair.runs.values()), raw))
    return {"id": key}


@router.get("/choices/{key}")
def load_pair(key: str):
    with database() as db:
        setup(db)
        row = db.execute("SELECT body FROM choices WHERE id=?", (key,)).fetchone()
        if not row or hashlib.sha256(row[0]).hexdigest() != key:
            raise HTTPException(404)
        return json.loads(row[0])


@router.delete("/choices/{key}")
def delete_pair(key: str):
    with database() as db:
        setup(db)
        if not db.execute("DELETE FROM choices WHERE id=?", (key,)).rowcount:
            raise HTTPException(404)
    return {"deleted": True}


@router.get("/clients/{client}/report")
def client_report(client: str):
    from .portfolio import portfolio
    with database() as db:
        setup(db)
        db.execute("BEGIN")
        data = portfolio(db, client)
        data["delivery"] = delivery_state(db, client, data)
        return data


def delivery_state(db, client, data):
    # A confirmation covers the underlying report records, not a particular PDF file.
    records = {k: v for k, v in data.items() if k != "generated"}
    raw = json.dumps([client, records], sort_keys=True).encode()
    version = hashlib.sha256(raw).hexdigest()
    row = db.execute("SELECT version,confirmed FROM client_delivery WHERE client=?", (client,)).fetchone()
    return dict(version=version, confirmed=row[1] if row else None, current=bool(row and row[0] == version))


class DeliveryUpdate(BaseModel):
    version: str = Field(pattern=r"^[a-f0-9]{64}$")
    confirmed: int | None
    delivered: bool


@router.put("/clients/{client}/delivery")
def update_delivery(client: str, change: DeliveryUpdate):
    from .portfolio import portfolio
    with database() as db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        data = portfolio(db, client)
        state = delivery_state(db, client, data)
        if change.version != state["version"] or change.confirmed != state["confirmed"]:
            raise HTTPException(409)
        if change.delivered:
            if not (any(s["points"] for s in data["sites"]) or data["tasks"] or data["topics"]):
                raise HTTPException(422)
            db.execute("INSERT OR REPLACE INTO client_delivery VALUES(?,?,?)",
                       (client, change.version, time.time_ns() // 1_000_000))
        else:
            db.execute("DELETE FROM client_delivery WHERE client=?", (client,))
        return delivery_state(db, client, data)


@router.get("/clients/delivery-status")
def client_delivery_status():
    """Return only client IDs and workflow labels, never the underlying evidence."""
    from .portfolio import portfolio
    with database() as db:
        setup(db)
        db.execute("BEGIN")
        # Match portfolio(): current site points plus archived tasks or follow-ups.
        available = {row[0] for row in db.execute("""
            SELECT DISTINCT e.client FROM evidence_scope e
            WHERE EXISTS (SELECT 1 FROM grants g WHERE g.project=e.project AND g.client=e.client)
               OR EXISTS (SELECT 1 FROM remediation r WHERE r.baseline=e.snapshot)
               OR EXISTS (SELECT 1 FROM correspondence c WHERE c.snapshot=e.snapshot)""")}
        result = {}
        for client, confirmed in db.execute("""SELECT c.id,d.confirmed FROM clients c
                LEFT JOIN client_delivery d ON d.client=c.id"""):
            if confirmed is None:
                result[client] = "pending" if client in available else "empty"
                continue
            try:
                state = delivery_state(db, client, portfolio(db, client))
            except (HTTPException, KeyError, ValueError, TypeError, IndexError):
                result[client] = "unknown"
                continue
            result[client] = "confirmed" if state["current"] else "changed"
        return result


@router.get("/clients/remediation")
def client_remediation():
    """List saved client tasks, including closed tasks and removed projects, without notes."""
    today = date.today().isoformat()
    with database() as db:
        setup(db)
        db.execute("BEGIN")
        groups = {}
        for sid, task, owner, due, state, linked, client, name, site, project, started in db.execute("""
                SELECT r.baseline,r.task,r.owner,r.due_date,r.state,r.retest IS NOT NULL,
                       c.id,c.name,e.name,e.project,s.started
                FROM remediation r JOIN evidence_scope e ON e.snapshot=r.baseline
                JOIN clients c ON c.id=e.client JOIN snapshots s ON s.id=r.baseline
                ORDER BY r.state='resolved',r.due_date IS NULL,r.due_date,c.name,e.name,s.started DESC,r.task"""):
            groups.setdefault(sid, []).append(dict(id=sid, task=task, owner=owner, due=due,
                state=state, linked=bool(linked), client=client, name=name, site=site,
                project=project, started=started))
        for sid, tasks in groups.items():
            governance.task_topics(db, sid, tasks)
        return dict(today=today, tasks=[task for group in groups.values() for task in group])
