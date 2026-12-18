"""Explicit local snapshots. Reading history never starts a scan or inference."""
import hmac
import json
import secrets
import sqlite3
import sys
from contextlib import closing, contextmanager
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
        DB.parent.mkdir(exist_ok=True, mode=0o700)
        DB.touch(mode=0o600, exist_ok=True)
        with closing(sqlite3.connect(DB)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA secure_delete=ON")
            db.execute("""CREATE TABLE IF NOT EXISTS snapshots (
                id TEXT PRIMARY KEY, started TEXT, kind TEXT, host TEXT, body BLOB)""")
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
    kind = "pdf" if data.get("mode") == "pdf" else "demo" if data["demo"] else "web"
    with database() as db:
        db.execute("INSERT OR IGNORE INTO snapshots VALUES (?,?,?,?,?)",
                   (key, data["started_utc"], kind, data.get("final_host", ""), raw))
    return {"id": key}


@router.get("")
def listing():
    if not DB.exists():
        return []
    with database() as db:
        return [dict(id=k, started=t, kind=m, host=h) for k, t, m, h in
                db.execute("SELECT id, started, kind, host FROM snapshots ORDER BY started DESC, id")]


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
        if not db.execute("DELETE FROM snapshots WHERE id=?", (key,)).rowcount:
            raise HTTPException(404)
    return {"deleted": True}


def changes(before, after):
    pdf = before.get("mode") == "pdf"
    if (pdf != (after.get("mode") == "pdf") or before["demo"] != after["demo"]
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
    return changes(*sorted(pair, key=lambda d: d["started_utc"]))
