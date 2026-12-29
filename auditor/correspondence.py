"""Private follow-up records. Never added to the signed report or client exports."""
import base64
import json
import secrets
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

from . import history

router = APIRouter(prefix="/history", dependencies=[Depends(history.local)])
TOPICS = set("source access versions conflict provider cookies tracking retention recipients collection "
             "transfer deletion withdrawal service".split())
TYPES = {"pdf": b"%PDF-", "png": b"\x89PNG\r\n\x1a\n", "jpg": b"\xff\xd8\xff"}
MAX_FILE = 2 * 1024 * 1024


def tables(db):
    db.execute("""CREATE TABLE IF NOT EXISTS correspondence (
        snapshot TEXT REFERENCES snapshots(id) ON DELETE CASCADE, topic TEXT,
        sent TEXT, due TEXT, closed INTEGER, replies TEXT, materials TEXT,
        revision INTEGER, updated TEXT, PRIMARY KEY(snapshot,topic))""")
    db.execute("""CREATE TABLE IF NOT EXISTS supporting_files (
        id TEXT PRIMARY KEY, snapshot TEXT, topic TEXT, kind TEXT, body BLOB,
        FOREIGN KEY(snapshot,topic) REFERENCES correspondence(snapshot,topic) ON DELETE CASCADE)""")


class Material(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)
    received: bool = False
    review: Literal["pending", "verified", "more"] = "pending"
    attachment: str | None = Field(default=None, pattern="^[a-f0-9]{32}$")
    upload: str | None = Field(default=None, max_length=2800000)


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    revision: int = Field(ge=0, strict=True)
    sent: date | None = None
    due: date | None = None
    closed: bool = False
    reply: str = Field(default="", max_length=2000)
    materials: list[Material] = Field(default_factory=list, max_length=12)


def records(db, key):
    return {topic: dict(sent=sent, due=due, closed=bool(closed), replies=json.loads(replies),
                        materials=json.loads(materials), revision=rev, updated=updated)
            for topic, sent, due, closed, replies, materials, rev, updated in db.execute(
                "SELECT topic,sent,due,closed,replies,materials,revision,updated FROM correspondence WHERE snapshot=?", (key,))}


def reminders(db):
    today = date.today().isoformat()
    result = []
    for sid, topic, sent, due, answered, materials, client, name, host, kind, started in db.execute("""
        SELECT c.snapshot,c.topic,c.sent,c.due,c.replies!='[]',c.materials,e.client,e.name,s.host,s.kind,s.started
        FROM correspondence c JOIN snapshots s ON s.id=c.snapshot
        LEFT JOIN evidence_scope e ON e.snapshot=c.snapshot WHERE c.closed=0"""):
        missing = sum(not m["received"] or m.get("review") == "more" for m in json.loads(materials))
        stage = "draft" if not sent else "waiting" if not answered else "missing" if missing else "review"
        result.append(dict(id=sid, topic=topic, client=client, name=name or host, kind=kind, started=started,
                           missing=missing, stage=stage, due=due, today=due == today, overdue=bool(due and due < today)))
    return result


def delivery_topics(db, key):
    """Only aggregate counts can cross the report boundary. No notes, names or files."""
    result = []
    for topic, sent, answered, materials, revision in db.execute(
            "SELECT topic,sent,replies!='[]',materials,revision FROM correspondence WHERE snapshot=? ORDER BY topic", (key,)):
        counts = dict(missing=0, pending=0, verified=0, more=0)
        for item in json.loads(materials):
            counts[item.get("review", "pending") if item["received"] else "missing"] += 1
        result.append(dict(id=key, topic=topic, sent=sent, answered=bool(answered), counts=counts, revision=revision))
    return result


@router.get("/{key}/delivery")
def delivery(key: str):
    with history.database() as db:
        tables(db)
        history.task_table(db)
        db.execute("BEGIN")
        history.read(db, key)
        tasks = {task: dict(state=state, due=due, retest=bool(retest), revision=rev)
                 for task, state, due, retest, rev in db.execute(
                     "SELECT task,state,due_date,retest,revision FROM remediation WHERE baseline=? ORDER BY task", (key,))}
        return dict(tasks=tasks, topics=delivery_topics(db, key), reviews=history.latest_reviews(db, key))


@router.get("/{key}/followups")
def listing(key: str):
    with history.database() as db:
        history.read(db, key)
        tables(db)
        return records(db, key)


@router.put("/{key}/followups/{topic}")
def save(key: str, topic: str, edit: Edit):
    if topic not in TOPICS or (edit.sent and edit.sent > date.today()):
        raise HTTPException(422, "Invalid question or date")
    if sum(bool(m.upload) for m in edit.materials) > 1:
        raise HTTPException(422, "Add one file at a time")
    with history.database() as db:
        db.execute("BEGIN IMMEDIATE")
        history.read(db, key)
        tables(db)
        old = records(db, key).get(topic, {})
        if old.get("revision", 0) != edit.revision:
            raise HTTPException(409, "Changed elsewhere")
        replies = old.get("replies", [])
        updated = datetime.now(timezone.utc).isoformat()
        if edit.reply:
            replies.append(dict(text=edit.reply, recorded=updated))
        if replies and not edit.sent:
            raise HTTPException(422, "Record the sending date first")
        existing = {m["attachment"]: m["kind"] for m in old.get("materials", []) if m.get("attachment")}
        materials, new = [], None
        for item in edit.materials:
            if item.review != "pending" and not (item.received or item.upload):
                raise HTTPException(422, "Review requires a received material")
            m = dict(name=item.name, received=item.received, review=item.review)
            if item.upload:
                if item.attachment:
                    raise HTTPException(422)
                try:
                    body = base64.b64decode(item.upload, validate=True)
                except ValueError:
                    raise HTTPException(422) from None
                kind = next((k for k, magic in TYPES.items() if body.startswith(magic)), None)
                if len(body) > MAX_FILE or not kind:
                    raise HTTPException(422, "Expected a PDF, JPEG or PNG up to 2 MiB")
                token = secrets.token_hex(16)
                new = (token, key, topic, kind, body)
                m.update(attachment=token, kind=kind, received=True)
            elif item.attachment:
                if item.attachment not in existing or not item.received:
                    raise HTTPException(422)
                m.update(attachment=item.attachment, kind=existing.pop(item.attachment))
            materials.append(m)
        db.execute("""INSERT INTO correspondence VALUES(?,?,?,?,?,?,?,?,?)
            ON CONFLICT(snapshot,topic) DO UPDATE SET sent=excluded.sent,due=excluded.due,
            closed=excluded.closed,replies=excluded.replies,materials=excluded.materials,
            revision=excluded.revision,updated=excluded.updated""",
                   (key, topic, edit.sent.isoformat() if edit.sent else None, edit.due.isoformat() if edit.due else None,
                    int(edit.closed), json.dumps(replies, ensure_ascii=False), json.dumps(materials, ensure_ascii=False),
                    edit.revision + 1, updated))
        for token in existing:
            db.execute("DELETE FROM supporting_files WHERE id=? AND snapshot=? AND topic=?", (token, key, topic))
        if new:
            db.execute("INSERT INTO supporting_files VALUES(?,?,?,?,?)", new)
            from .vault import LIMIT
            pages = db.execute("PRAGMA page_count").fetchone()[0]
            if pages * db.execute("PRAGMA page_size").fetchone()[0] + 64 > LIMIT:
                raise HTTPException(413, "Backup capacity exceeded")
        return records(db, key)[topic]


@router.get("/{key}/followups/{topic}/file/{token}")
def download(key: str, topic: str, token: str):
    with history.database() as db:
        tables(db)
        row = db.execute("SELECT body FROM supporting_files WHERE snapshot=? AND topic=? AND id=?",
                         (key, topic, token)).fetchone()
        if not row:
            raise HTTPException(404)
        return Response(row[0], media_type="application/octet-stream", headers={
            "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": "attachment"})


class SentBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topics: set[str] = Field(min_length=1, max_length=len(TOPICS))


@router.post("/{key}/followups/sent")
def mark_sent(key: str, batch: SentBatch):
    """Record an external send once, without replacing replies or reopening closed work."""
    if not batch.topics <= TOPICS:
        raise HTTPException(422)
    with history.database() as db:
        db.execute("BEGIN IMMEDIATE")
        history.read(db, key)
        tables(db)
        now = datetime.now(timezone.utc).isoformat()
        count = 0
        for topic in batch.topics:
            count += db.execute("""INSERT INTO correspondence VALUES(?,?,?,NULL,0,'[]','[]',1,?)
                ON CONFLICT(snapshot,topic) DO UPDATE SET sent=excluded.sent,
                revision=correspondence.revision+1,updated=excluded.updated
                WHERE correspondence.sent IS NULL AND correspondence.closed=0""",
                                (key, topic, date.today().isoformat(), now)).rowcount
        return dict(count=count, records=records(db, key))
