"""Local client register. The approved entry URL is the immutable project URL."""
from datetime import date
import secrets

from fastapi import HTTPException
from pydantic import BaseModel, Field

from . import history


class Client(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    contact: str = Field(default="", max_length=160)
    notes: str = Field(default="", max_length=500)


class Grant(BaseModel):
    client: str = Field(pattern=r"^[a-f0-9]{32}$")
    reference: str = Field(min_length=1, max_length=120)
    start: date
    end: date
    enabled: bool = True


def delivery_table(db):
    db.execute("""CREATE TABLE IF NOT EXISTS client_delivery (
        client TEXT PRIMARY KEY REFERENCES clients(id) ON DELETE CASCADE,
        version TEXT NOT NULL, confirmed INTEGER NOT NULL)""")


def tables(db):
    db.execute("""CREATE TABLE IF NOT EXISTS clients (
        id TEXT PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE, contact TEXT, notes TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS grants (
        project TEXT PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
        client TEXT NOT NULL REFERENCES clients(id), reference TEXT,
        start TEXT, end TEXT, enabled INTEGER)""")
    db.execute("""CREATE TABLE IF NOT EXISTS evidence_scope (
        snapshot TEXT PRIMARY KEY REFERENCES snapshots(id) ON DELETE CASCADE,
        project TEXT, client TEXT, name TEXT, url TEXT)""")
    db.execute("CREATE INDEX IF NOT EXISTS client_evidence ON evidence_scope(client,project)")
    delivery_table(db)
    history.task_table(db)


def profile(db, data, key=None):
    if not data.name.strip():
        raise HTTPException(422)
    fields = (data.name.strip(), data.contact.strip(), data.notes.strip())
    if key:
        changed = db.execute("UPDATE OR IGNORE clients SET name=?,contact=?,notes=? WHERE id=?",
                             (*fields, key))
    else:
        key = secrets.token_hex(16)
        changed = db.execute("INSERT OR IGNORE INTO clients VALUES(?,?,?,?)", (key, *fields))
    if not changed.rowcount:
        raise HTTPException(409, "client_conflict")
    return {"id": key}


def grant(db, key, data):
    if (not data.reference.strip() or data.start > data.end or
            not db.execute("SELECT 1 FROM clients WHERE id=?", (data.client,)).fetchone()):
        raise HTTPException(422, "invalid_grant")
    old = authorization(db, key)
    if old and old["client"] != data.client:
        raise HTTPException(409, "client_locked")
    if not old and db.execute("SELECT 1 FROM visits WHERE project=?", (key,)).fetchone():
        raise HTTPException(409, "client_locked")
    db.execute("INSERT OR REPLACE INTO grants VALUES(?,?,?,?,?,?)",
               (key, data.client, data.reference.strip(), data.start.isoformat(),
                data.end.isoformat(), data.enabled))
    return authorization(db, key)


def authorization(db, key):
    row = db.execute("SELECT client,reference,start,end,enabled FROM grants WHERE project=?", (key,)).fetchone()
    if not row:
        return None
    client, reference, start, end, enabled = row
    today = date.today().isoformat()
    state = "paused" if not enabled else "future" if today < start else "expired" if today > end else "active"
    return dict(client=client, reference=reference, start=start, end=end, enabled=bool(enabled), state=state)


def task_topic(report, key):
    """Expose only the topic for the work list, keeping quotes and notes in the report."""
    if key.startswith("page:"):
        _, index, key = key.split(":", 2)
        report = report["pages"][int(index)]["report"]
    if key in ("coverage", "wording"):
        return key
    source, index = key.split(":")
    rows = report["overview"] if source == "excerpt" else report["comparison"]["rows"]
    return rows[int(index)].get("topic", "未识别")


def task_topics(db, sid, tasks):
    if not tasks:
        return
    try:
        report = history.read(db, sid)
        for task in tasks:
            task["topic"] = task_topic(report, task["task"])
    except (HTTPException, KeyError, IndexError, ValueError, TypeError):
        # A damaged or older snapshot must not hide unrelated records.
        pass


def independent_work(db):
    """Include explicitly tracked work outside client archives, without notes or names."""
    today = date.today().isoformat()
    reports = {}
    for sid, started, kind, host, task, due, linked in db.execute("""
        SELECT s.id,s.started,s.kind,s.host,r.task,r.due_date,r.retest IS NOT NULL
        FROM remediation r JOIN snapshots s ON r.baseline=s.id
        LEFT JOIN evidence_scope e ON e.snapshot=s.id
        WHERE e.snapshot IS NULL AND r.state!='resolved'
        ORDER BY s.started DESC,r.task"""):
        visit = reports.setdefault(sid, dict(id=sid, started=started, kind=kind, host=host, tasks=[]))
        visit["tasks"].append(dict(task=task, due=due, today=due == today, overdue=bool(due and due < today), linked=bool(linked)))
    for sid, visit in reports.items():
        task_topics(db, sid, visit["tasks"])
    recent = db.execute("""
        SELECT s.id,s.started,s.kind,s.host FROM snapshots s
        LEFT JOIN visits v ON v.snapshot=s.id
        LEFT JOIN evidence_scope e ON e.snapshot=s.id
        WHERE v.snapshot IS NULL AND e.snapshot IS NULL
        ORDER BY s.kind='demo',s.started DESC,s.rowid DESC LIMIT 1""").fetchone()
    return list(reports.values()), (dict(zip(("id", "started", "kind", "host"), recent)) if recent else None)


def profiles(db):
    result = []
    today = date.today().isoformat()
    # Let the workspace refresh when another local tab records or undoes delivery.
    for key, name, contact, notes, confirmed in db.execute("""
            SELECT c.id,c.name,c.contact,c.notes,d.confirmed FROM clients c
            LEFT JOIN client_delivery d ON d.client=c.id ORDER BY c.name"""):
        archive = []
        work = {}
        for sid, task, owner, due, state, retest in db.execute("""
            SELECT baseline, task, owner, due_date, state, retest FROM remediation
            JOIN evidence_scope ON snapshot=baseline WHERE client=? AND state!='resolved'
            ORDER BY due_date IS NULL, due_date, task""", (key,)):
            work.setdefault(sid, []).append(dict(task=task, owner=owner, due=due, state=state,
                                                  today=due == today, overdue=bool(due and due < today), linked=bool(retest)))
        for sid, project, title, url, started, count, overdue, verified in db.execute("""
            SELECT e.snapshot,e.project,e.name,e.url,s.started,
              count(r.task),sum(CASE WHEN r.state!='resolved' AND r.due_date<? THEN 1 ELSE 0 END),
              sum(CASE WHEN r.retest IS NOT NULL THEN 1 ELSE 0 END)
            FROM evidence_scope e JOIN snapshots s ON s.id=e.snapshot
            LEFT JOIN remediation r ON r.baseline=e.snapshot WHERE e.client=?
            GROUP BY e.snapshot ORDER BY s.started DESC""", (today, key)):
            task_topics(db, sid, work.get(sid))
            archive.append(dict(id=sid, project=project, name=title, url=url, started=started,
                                tasks=work.get(sid, []), tracked=count, overdue=overdue, linked=verified))
        result.append(dict(id=key, name=name, contact=contact, notes=notes, archive=archive, delivery_updated=confirmed))
    return result
