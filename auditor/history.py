"""Explicit local snapshots. Reading history never starts a scan or inference."""
from datetime import date, datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
import hmac
import json
import secrets
import sqlite3
import sys
from contextlib import contextmanager
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path

from .insight import change_excerpts
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse

DB = Path(__file__).resolve().parents[1] / "reports" / "history.sqlite3"
if getattr(sys, "frozen", False):
    DB = Path.home() / ".ai-privacy-auditor" / "history.sqlite3"
KEY = secrets.token_bytes(32)


def signed(report):
    response = JSONResponse(report, headers={"Cache-Control": "no-store"})
    response.headers["X-Review"] = hmac.digest(KEY, response.body, "sha256").hex()
    return response


def local(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if request.headers.get("x-history") != "1" or request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
        raise HTTPException(403)


router = APIRouter(prefix="/history", dependencies=[Depends(local)])


@contextmanager
def database():
    try:
        from .vault import connection
        with connection() as db:
            yield db
    except (sqlite3.Error, OSError):
        raise HTTPException(503, "History unavailable")


@router.post("")
async def save(request: Request):
    raw = await request.body()
    token = request.headers.get("x-review", "").encode()
    if not hmac.compare_digest(token, hmac.digest(KEY, raw, "sha256").hex().encode()):
        raise HTTPException(409, "Review expired or modified")
    data = json.loads(raw)
    key = sha256(raw).hexdigest()
    kind = "notice" if data.get("mode") == "notice" else "assisted" if data.get("assisted") else "pdf" if data.get("mode") == "pdf" else "demo" if data["demo"] else "web"
    with database() as db:
        if data.get("engagement") or data.get("supplement"):
            read(db, key)
            return {"id": key}
        db.execute("INSERT OR IGNORE INTO snapshots VALUES (?,?,?,?,?)",
                   (key, data["started_utc"], kind, data.get("final_host", ""), raw))
    return {"id": key}


@router.get("")
def listing():
    if not DB.exists():
        return []
    with database() as db:
        task_table(db)
        return [dict(id=k, started=t, kind=m, host=h, tracked=n, resolved=done) for k, t, m, h, n, done in
                db.execute("""SELECT s.id, s.started, s.kind, s.host, count(r.task),
                              sum(CASE WHEN r.state='resolved' THEN 1 ELSE 0 END)
                              FROM snapshots s LEFT JOIN remediation r ON s.id=r.baseline
                              GROUP BY s.id ORDER BY s.started DESC,s.id""")]


@router.get("/{key}/versions")
def versions(key: str):
    with database() as db:
        read(db, key)
        return [dict(id=k, updated=t, verified=bool(v)) for k, t, v in db.execute(
            """SELECT id, started, json_extract(CAST(body AS TEXT),'$.supplement.verified')
               FROM snapshots WHERE kind='revision'
               AND json_extract(CAST(body AS TEXT),'$.supplement.original')=? ORDER BY started DESC""", (key,))]


def read(db, key):
    row = db.execute("SELECT body FROM snapshots WHERE id=?", (key,)).fetchone()
    if not row:
        raise HTTPException(404)
    if sha256(row[0]).hexdigest() != key:
        raise HTTPException(409)
    return json.loads(row[0])


@router.get("/{key}")
def reopen(key: str):
    with database() as db:
        return signed(read(db, key))


@router.delete("/{key}")
def remove(key: str):
    with database() as db:
        if db.execute("""SELECT 1 FROM snapshots WHERE kind='revision'
                       AND json_extract(CAST(body AS TEXT),'$.supplement.original')=? LIMIT 1""", (key,)).fetchone():
            raise HTTPException(409, "linked")
        if not db.execute("DELETE FROM snapshots WHERE id=?", (key,)).rowcount:
            raise HTTPException(404)
    return {"deleted": True}


def changes(before, after):
    if before.get("mode") != after.get("mode") or bool(before.get("assisted")) != bool(after.get("assisted")):
        raise HTTPException(422, "Choose matching review modes")
    pdf = before.get("mode") in ("pdf", "notice")
    if (before["demo"] != after["demo"]
            or before.get("final_host") != after.get("final_host")):
        raise HTTPException(422, "Choose two PDFs or the same host and visit type")
    old, new = before["policy"], after["policy"]
    result = dict(pdf=pdf, sources=[p.get("source") for p in (old, new)],
                  partial=any(p.get("truncated") for p in (old, new)), lines=[],
                  available=bool(old.get("text") and new.get("text")))
    if result["available"]:
        a, b = old["text"].splitlines(), new["text"].splitlines()
        count = 0
        for op, i, j, k, l in SequenceMatcher(None, a, b).get_opcodes():
            if op == "equal":
                continue
            for side, lines, start, end in (("-", a, i, j), ("+", b, k, l)):
                count += end - start
                for n in range(start, min(end, start+200-len(result["lines"]))):
                    result["lines"].append([side, n+1, lines[n]])
        result["count"] = count
        if count <= 200 and not result["partial"] and result["sources"][0] == result["sources"][1]:
            result["excerpts"] = change_excerpts(result["lines"])
    if not pdf:
        def delta(extract):
            a, b = map(extract, (before, after))
            return {"added": sorted(b-a), "absent": sorted(a-b)}
        result["hosts"] = delta(lambda d: {r["host"] for r in d["third_party_attempts"]})
        result["cookies"] = delta(lambda d: {(r["name"], r["domain"], r["secure"], r["httpOnly"], r["sameSite"])
                                              for r in d["cookies"]})
    return result


@router.get("/{first}/compare/{second}")
def compare_saved(first: str, second: str):
    if first == second:
        raise HTTPException(422)
    with database() as db:
        pair = [read(db, key) for key in (first, second)]
        if any(item.get("supplement") for item in pair):
            raise HTTPException(422, "Not a new visit")
        if pair[0].get("engagement", {}).get("project") != pair[1].get("engagement", {}).get("project"):
            raise HTTPException(422, "Choose the same client project")
    return changes(*sorted(pair, key=lambda d: d["started_utc"]))


# Annotations live outside the signed snapshot. Deleting a later observation
# invalidates the link only, while deleting the baseline removes its work log.
def review_table(db):
    db.execute("""CREATE TABLE IF NOT EXISTS finding_reviews (
        snapshot TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
        task TEXT NOT NULL, revision INTEGER NOT NULL, outcome TEXT NOT NULL,
        reviewer TEXT NOT NULL, rationale TEXT NOT NULL, updated TEXT NOT NULL,
        PRIMARY KEY(snapshot, task, revision))""")


class FindingReview(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    outcome: Literal["confirmed", "explained", "false_positive", "needs_evidence", "unreviewed"]
    revision: int = Field(ge=0, strict=True)
    reviewer: str = Field(default="", max_length=100)
    rationale: str = Field(default="", max_length=500)


def latest_reviews(db, key, *, private=False):
    fields = ",r.reviewer,r.rationale" if private else ""
    rows = db.execute(f"""SELECT r.task,r.outcome,r.revision,r.updated{fields}
        FROM finding_reviews r JOIN (
            SELECT task,MAX(revision) AS revision FROM finding_reviews WHERE snapshot=? GROUP BY task
        ) latest ON latest.task=r.task AND latest.revision=r.revision
        WHERE r.snapshot=? ORDER BY r.task""", (key, key))
    return {task: dict(outcome=outcome, revision=rev, updated=updated,
                       **(dict(reviewer=extra[0], rationale=extra[1]) if private else {}))
            for task, outcome, rev, updated, *extra in rows}


@router.get("/{key}/reviews/{task}")
def review_log(key: str, task: str):
    with database() as db:
        if task not in valid_tasks(read(db, key)):
            raise HTTPException(422, "Unknown finding")
        review_table(db)
        return [dict(outcome=outcome, revision=rev, updated=updated, reviewer=name, rationale=note)
                for outcome, rev, updated, name, note in db.execute(
                    """SELECT outcome,revision,updated,reviewer,rationale FROM finding_reviews
                       WHERE snapshot=? AND task=? ORDER BY revision DESC""", (key, task))]


@router.put("/{key}/reviews/{task}")
def record_review(key: str, task: str, edit: FindingReview):
    return save_finding(key, task, review=edit)["review"]


def write_review(db, key, task, edit):
    rev = db.execute("SELECT MAX(revision) FROM finding_reviews WHERE snapshot=? AND task=?",
                     (key, task)).fetchone()[0] or 0
    if rev != edit.revision:
        raise HTTPException(409, "Review changed")
    updated = datetime.now(timezone.utc).isoformat()
    db.execute("INSERT INTO finding_reviews VALUES (?,?,?,?,?,?,?)",
               (key, task, rev+1, edit.outcome, edit.reviewer, edit.rationale, updated))
    return dict(outcome=edit.outcome, revision=rev+1, updated=updated,
                reviewer=edit.reviewer, rationale=edit.rationale)


def task_table(db):
    review_table(db)
    db.execute("""CREATE TABLE IF NOT EXISTS remediation (
        baseline TEXT REFERENCES snapshots(id) ON DELETE CASCADE,
        task TEXT NOT NULL, state TEXT NOT NULL, note TEXT NOT NULL,
        retest TEXT REFERENCES snapshots(id) ON DELETE SET NULL,
        revision INTEGER NOT NULL, updated TEXT NOT NULL,
        PRIMARY KEY(baseline, task))""")
    columns = {row[1] for row in db.execute("PRAGMA table_info(remediation)")}
    if "owner" not in columns:
        db.execute("ALTER TABLE remediation ADD COLUMN owner TEXT NOT NULL DEFAULT ''")
    if "due_date" not in columns:
        db.execute("ALTER TABLE remediation ADD COLUMN due_date TEXT")


def valid_tasks(data):
    for index, item in enumerate(data.get("pages", [])):
        if "report" in item:
            for child in valid_tasks(item["report"]):
                yield f"page:{index}:{child}"
            if item["consistency"]["wording"] == "different":
                yield f"page:{index}:wording"
    policy = data["policy"]
    if not policy.get("text") or policy.get("truncated") or policy.get("empty_pages"):
        yield "coverage"
    pdf = data.get("mode") in ("pdf", "notice")
    if not pdf:
        for i, _ in enumerate(data.get("comparison", {}).get("rows", [])):
            yield f"row:{i}"
    for i, item in enumerate(data.get("overview", [])):
        if pdf or item.get("flags"):
            yield f"excerpt:{i}"


def matching_page(before, after, task):
    if not task.startswith("page:"):
        return before, after, task
    _, index, local = task.split(":", 2)
    item = before["pages"][int(index)]
    if before.get("page_scope") == after.get("page_scope") and before.get("page_scope"):
        for other in after.get("pages", []):
            if other["path"] == item["path"] and "report" in other:
                return item["report"], other["report"], local
    raise HTTPException(422, "Repeat the same page set successfully")


def candidates(db, key):
    if db.execute("SELECT 1 FROM snapshots WHERE id=? AND kind='revision'", (key,)).fetchone():
        return []
    # Two tracked URLs can share a host. Keep a project baseline scoped to
    # its own visits while the project exists, including scheduled visits.
    project = None
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='visits'").fetchone():
        project = db.execute("SELECT project FROM visits WHERE snapshot=?", (key,)).fetchone()
    scope = " AND b.id IN (SELECT snapshot FROM visits WHERE project=?)" if project else ""
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='evidence_scope'").fetchone():
        owned = db.execute("SELECT project FROM evidence_scope WHERE snapshot=?", (key,)).fetchone()
        if owned:
            project = owned
            scope = " AND b.id IN (SELECT snapshot FROM evidence_scope WHERE project=?)"
        else:
            scope += " AND b.id NOT IN (SELECT snapshot FROM evidence_scope)"
    return [dict(id=k, started=started) for k, started in db.execute("""
        SELECT b.id,b.started FROM snapshots a JOIN snapshots b
        ON a.kind=b.kind AND a.host=b.host AND julianday(b.started)>julianday(a.started)
        WHERE a.id=?""" + scope + " ORDER BY b.started DESC,b.id", (key, *(project or ())))]


@router.get("/{key}/tasks")
def tasks(key: str, only: str | None = None):
    with database() as db:
        read(db, key)
        task_table(db)
        records = {task: dict(owner=owner, due_date=due, state=state, note=note, retest=retest, revision=rev, updated=updated)
                   for task, state, note, retest, rev, updated, owner, due in db.execute(
                       """SELECT task,state,note,retest,revision,updated,owner,due_date FROM remediation
                           WHERE baseline=? AND (? IS NULL OR task=?)""", (key, only, only))}
        return dict(records=records, candidates=candidates(db, key), reviews=latest_reviews(db, key, private=True))


class TaskEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    state: Literal["pending", "active", "resolved"]
    note: str = Field(max_length=1000)
    owner: str = Field(default="", max_length=100)
    due_date: date | None = None
    revision: int = Field(ge=0, strict=True)
    retest: str | None = Field(default=None, pattern="^[a-f0-9]{64}$")


@router.put("/{key}/tasks/{task}")
def update_task(key: str, task: str, edit: TaskEdit):
    return save_finding(key, task, remediation=edit)["remediation"]


class FindingEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review: FindingReview | None = None
    remediation: TaskEdit | None = None


@router.put("/{key}/findings/{task}")
def update_finding(key: str, task: str, edit: FindingEdit):
    return save_finding(key, task, review=edit.review, remediation=edit.remediation)


def save_finding(key, task, *, review=None, remediation=None):
    """A conflict in either record rolls back the whole finding, including review history."""
    if review is None and remediation is None:
        raise HTTPException(422, "Empty edit")
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        task_table(db)
        baseline = read(db, key)
        if task not in valid_tasks(baseline):
            raise HTTPException(422, "Unknown task")
        result = {}
        if review is not None:
            result["review"] = write_review(db, key, task, review)
        if remediation is not None:
            result["remediation"] = write_remediation(db, key, task, remediation, baseline)
        return result


def write_remediation(db, key, task, edit, baseline):
    if edit.retest:
        if not any(row["id"] == edit.retest for row in candidates(db, key)):
            raise HTTPException(422, "Choose a later compatible review")
        matching_page(baseline, read(db, edit.retest), task)
    row = db.execute("SELECT revision FROM remediation WHERE baseline=? AND task=?",
                     (key, task)).fetchone()
    if (row[0] if row else 0) != edit.revision:
        raise HTTPException(409, "Task changed")
    updated = datetime.now(timezone.utc).isoformat()
    db.execute("INSERT OR REPLACE INTO remediation (baseline,task,state,note,retest,revision,updated,owner,due_date) VALUES (?,?,?,?,?,?,?,?,?)",
               (key, task, edit.state, edit.note, edit.retest, edit.revision+1, updated, edit.owner.strip(), edit.due_date.isoformat() if edit.due_date else None))
    return dict(owner=edit.owner.strip(), due_date=edit.due_date, state=edit.state, note=edit.note, retest=edit.retest,
                revision=edit.revision+1, updated=updated)


def task_evidence(report, task, baseline):
    """Match an immutable baseline item by host or topic, never by later row order."""
    p = report["policy"]
    if task == "coverage":
        return [dict(available=bool(p.get("text")), truncated=bool(p.get("truncated")),
                     empty=p.get("empty_pages", []))]
    kind, index = task.split(":")
    if kind == "excerpt":
        topic = baseline["overview"][int(index)]["topic"]
        return [dict(quote=c["quote"], flags=c.get("flags", []), truncated=c.get("truncated", False))
                for c in report.get("overview", []) if c["topic"] == topic]
    original = baseline["comparison"]["rows"][int(index)]
    result = []
    for row in report.get("comparison", {}).get("rows", []):
        if "requests" in original:
            if "requests" not in row or row["observed"] != original["observed"]:
                continue
        elif original["topic"] != row["topic"]:
            continue
        result.append(dict(topic=row["topic"], status=row["status"],
                           truncated=any(c.get("partial") or c.get("exception", {}).get("partial") for c in row["citations"]),
                           quotes=[part["quote"] for c in row["citations"]
                                   for part in (c, c.get("exception")) if part],
                           requests=sorted([r["host"], r["type"], r["count"]]
                                           for i in row.get("requests", [])
                                           for r in [report["third_party_attempts"][i]]),
                           cookies=sorted([c["name"], c["domain"], c.get("secure"), c.get("httpOnly"),
                                           c.get("sameSite")] for i in row.get("cookies", [])
                                          for c in [report["cookies"][i]])))
        signals = sorted([r["type"], r["role"], r["count"], bool(r.get("blocked_by_guard"))]
                         for i in row.get("requests", []) for r in [report["third_party_attempts"][i]]
                         if r.get("role"))
        if signals:
            result[-1]["signals"] = signals
    return result


@router.get("/{key}/tasks/{task}/compare/{later}")
def verify_task(key: str, task: str, later: str):
    with database() as db:
        before = read(db, key)
        if task not in valid_tasks(before) or not any(c["id"] == later for c in candidates(db, key)):
            raise HTTPException(422)
        after = read(db, later)
    main_before, main_after = before, after
    before, after, task = matching_page(before, after, task)
    if task == "wording":
        from .multipage import consistency
        checks = [consistency(m, p) for m, p in ((main_before, before), (main_after, after))]
        changed = any(a["policy"].get("source") != b["policy"].get("source")
                      for a, b in ((before, after), (main_before, main_after)))
        gap = any(c["wording"] == "unknown" for c in checks)
        texts = [(m["policy"].get("text"), p["policy"].get("text"))
                 for m, p in ((main_before, before), (main_after, after))]
        outcome = "inconclusive" if gap or changed else ("same" if texts[0] == texts[1] else "changed")
        return dict(before=[dict(quotes=checks[0].get("samples", []))],
                    after=[dict(quotes=checks[1].get("samples", []))], outcome=outcome,
                    source_changed=changed, rules_changed=False, incomplete=gap, started=after["started_utc"])
    old, new = (task_evidence(r, task, before) for r in (before, after))
    a, b = before["policy"], after["policy"]
    incomplete = any(not p.get("text") or p.get("truncated") or p.get("empty_pages") for p in (a, b))
    different = a.get("source") != b.get("source")
    versions = ("comparison", "services") if task.startswith("row:") else ()
    rules_changed = any(before.get(k, {}).get("version") != after.get(k, {}).get("version")
                        for k in versions)
    short_source = any(p.get("status") == "正文较短，可能仅为简介" for p in (a, b))
    if task != "coverage" and (rules_changed or incomplete or short_source or different
                               or any(x.get("truncated") for x in old+new)):
        outcome = "inconclusive"
    elif not new:
        outcome = "absent"
    else:
        outcome = "same" if old == new else "changed"
    return dict(before=old, after=new, outcome=outcome, source_changed=different, rules_changed=rules_changed,
                incomplete=bool(incomplete), started=after["started_utc"])


@router.get("/{key}/trend")
def trend(key: str):
    from .multipage import point, wording
    with database() as db:
        current = read(db, key)
        if not current.get("page_scope"):
            raise HTTPException(422)
        keys = db.execute("""SELECT id FROM snapshots WHERE host=? AND kind=? AND started<=?
                             ORDER BY started DESC LIMIT 80""",
                          (current["final_host"], "demo" if current["demo"] else "web",
                           current["started_utc"]))
        rows = []
        previous = None
        for (identifier,) in keys:
            report = read(db, identifier)
            if report.get("engagement", {}).get("project") != current.get("engagement", {}).get("project"):
                continue
            if report.get("page_scope") != current["page_scope"]:
                continue
            row = point(report)
            texts = {"": wording(report["policy"])}
            for item in report.get("pages", []):
                texts[item["path"]] = wording(item.get("report", {}).get("policy", {}))
            if previous is not None:
                valid = [p for p in texts if texts[p] and previous.get(p)]
                rows[-1]["compared"] = len(valid)
                rows[-1]["changed"] = sum(texts[p] != previous[p] for p in valid)
            previous = texts
            rows.append(row)
            if len(rows) == 8:
                break
        return rows[::-1]
