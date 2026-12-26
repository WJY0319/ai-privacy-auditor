"""Reassess saved website observations without revisiting the site."""
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import history
from .multipage import consistency

router = APIRouter(prefix="/history", dependencies=[Depends(history.local)])


class Supplement(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    raw: str = Field(max_length=4_000_000)
    signature: str = Field(pattern=r"^[a-f0-9]{64}$")
    verified: bool = False


def store(db, report, root, source_type, acquired, verified):
    from .app import finish

    now = datetime.now(timezone.utc).isoformat()
    report["supplement"] = dict(original=root, original_version=report["version"],
                                source_type=source_type, acquired=acquired,
                                updated=now, verified=verified)
    report.pop("partial", None)
    finish(report, [group["code"] for group in report["legal_review"]["groups"]])
    for item in report.get("pages", []):
        child = item.get("report")
        if child:
            item["consistency"] = consistency(report, child)
        if not child or child.get("partial") or child["comparison"].get("coverage") != "extracted":
            report["partial"] = True
    if not verified:
        report["partial"] = True
    raw = history.signed(report).body
    key = sha256(raw).hexdigest()
    db.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)",
               (key, now, "revision", report["final_host"], raw))
    return {"id": key}


@router.post("/{key}/supplement")
def supplement(key: str, data: Supplement):
    digest = hmac.digest(history.KEY, data.raw.encode(), "sha256").hex()
    if not hmac.compare_digest(data.signature, digest):
        raise HTTPException(409, "expired")
    source = json.loads(data.raw)
    if (source.get("mode") not in ("notice", "pdf") or source.get("demo")
            or not source["policy"].get("text", "").strip()):
        raise HTTPException(422, "source")
    with history.database() as db:
        report = history.read(db, key)
        if (report.get("mode") or report.get("demo") or report.get("supplement")
                or not report.get("final_host") or not report.get("version", "").startswith(("4.", "5."))):
            raise HTTPException(422, "website")
        report["policy"] = source["policy"]
        return store(db, report, key, source["mode"], source["started_utc"], data.verified)


@router.post("/{key}/verify-policy")
def verify(key: str):
    with history.database() as db:
        report = history.read(db, key)
        link = report.get("supplement")
        if not link:
            policy = report.get("policy", {})
            if (report.get("demo") or report.get("mode") or not report.get("final_host")
                    or not report.get("version", "").startswith(("4.", "5.")) or not policy.get("source")
                    or not policy.get("text", "").strip()):
                raise HTTPException(422)
            return store(db, report, key, "notice", report["started_utc"], True)
        if link["verified"]:
            raise HTTPException(422)
        original = history.read(db, link["original"])
        original["policy"] = report["policy"]
        return store(db, original, link["original"], link["source_type"], link["acquired"], True)
