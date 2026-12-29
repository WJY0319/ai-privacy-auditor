from .insight import analyze as local_analysis
from .consent import run as consent_run
from typing import Literal
from .frameworks import review
import asyncio
from .decision import gate, INSTRUCTION
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field
from playwright.async_api import Error
from starlette.middleware.trustedhost import TrustedHostMiddleware

import httpx
from fastapi.responses import JSONResponse
from .access import AccessError, reason
from .scan import scan, DEMO
from .multipage import targets, consistency, scope, DEMO_PATHS
from .pdf import MAX_BYTES, document_report
from . import report_pdf
from .compare import compare
from . import rejection
from .local_ai import MODEL, Passage, interpret, inventory
from .history import router, signed
from .brief import overview, caution
from . import __version__, ai_setup, projects, vault, correspondence, revisions

app = FastAPI(title="AI Privacy Auditor", version=__version__, lifespan=projects.lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.include_router(router)
app.include_router(report_pdf.router)
app.include_router(revisions.router)
app.include_router(correspondence.router)
app.include_router(projects.router)
app.include_router(vault.router)
app.include_router(ai_setup.router)
slot = projects.slot


class Input(BaseModel):
    url: str = Field(default="", max_length=2048)
    policy_url: str = Field(default="", max_length=2048)
    demo: bool = False
    revised: bool = False
    paths: list[str] = Field(default_factory=list, max_length=3)
    capture: bool = False
    assisted: bool = False
    policy_only: bool = False
    demo_language: Literal["zh", "en"] = "zh"
    jurisdictions: list[Literal["AU", "EU", "CN"]] = Field(default_factory=lambda: ["AU", "EU", "CN"], max_length=3)


@app.get("/setup", include_in_schema=False)
def setup_status():
    return {"browser": getattr(app.state, "browser_ready", None)}


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok", "version": app.version}


@app.get("/", response_class=HTMLResponse)
def home():
    return Path(__file__).with_name("index.html").read_text(encoding="utf-8")


@app.get("/demo", include_in_schema=False)
def demo_page():
    return FileResponse(Path(__file__).with_name("demo.html"), media_type="text/html")


@app.get("/workspace.css", include_in_schema=False)
def stylesheet():
    return FileResponse(Path(__file__).with_name("workspace.css"), media_type="text/css")


@app.get("/ai_setup.js", include_in_schema=False)
def setup_script():
    return FileResponse(Path(__file__).with_name("ai_setup.js"), media_type="text/javascript")


@app.get("/delivery.js", include_in_schema=False)
def delivery_script():
    return FileResponse(Path(__file__).with_name("delivery.js"), media_type="text/javascript")


@app.get("/followup.js", include_in_schema=False)
def followup_script():
    return FileResponse(Path(__file__).with_name("followup.js"), media_type="text/javascript")


@app.get("/remediation.js", include_in_schema=False)
def remediation_script():
    return FileResponse(Path(__file__).with_name("remediation.js"), media_type="text/javascript")


@app.get("/guided.js", include_in_schema=False)
def guided_script():
    return FileResponse(Path(__file__).with_name("guided.js"), media_type="text/javascript")


@app.get("/ui.js", include_in_schema=False)
def script():
    return FileResponse(Path(__file__).with_name("ui.js"), media_type="text/javascript")


@app.post("/discover")
async def discover_pages(data: Input, request: Request):
    if request.headers.get("x-discover") != "1" or request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
        raise HTTPException(403)
    if slot.locked():
        raise HTTPException(429)
    async with slot:
        try:
            url = data.url.strip()
            from urllib.parse import urlsplit
            if urlsplit(url).query or urlsplit(url).fragment:
                raise ValueError
            return JSONResponse(await asyncio.wait_for(scan(url, discovery_only=True), 30),
                                headers={"Cache-Control": "no-store"})
        except (ValueError, Error, TimeoutError):
            raise HTTPException(400, "Check the final public URL")


# One opaque per-run key, never URLs, screenshots or report data.
progress = {}
confirmations = {}


@app.post("/audit/confirm")
async def confirm_visit(request: Request, cancel: bool = False):
    token = request.headers.get("x-audit-token")
    future = confirmations.get(token)
    if request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
        raise HTTPException(403)
    if not future or future.done():
        raise HTTPException(409)
    future.set_result(not cancel)
    return {"received": True}


@app.get("/audit/progress")
async def audit_progress(request: Request):
    token = request.headers.get("x-audit-token")
    if token not in progress:
        raise HTTPException(404)
    return JSONResponse(progress[token], headers={"Cache-Control": "no-store"})


@app.post("/audit")
async def audit(data: Input, request: Request):
    if slot.locked():
        raise HTTPException(429, "请等当前观测结束。")
    async with slot:
        token = request.headers.get("x-audit-token")
        if token and len(token) == 32:
            progress[token] = {"index": 0, "stage": "start"}

        def stage(name):
            if token in progress:
                progress[token]["stage"] = name

        try:
            if data.assisted and (token not in progress or data.demo or data.paths or data.policy_only
                                  or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"):
                raise HTTPException(422)
            if data.policy_only and (data.paths or data.capture or data.demo or data.policy_url):
                raise HTTPException(422)

            async def confirm(page):
                stage("manual")
                future = asyncio.get_running_loop().create_future()
                confirmations[token] = future
                try:
                    for _ in range(180):
                        if page.is_closed():
                            raise AccessError("cancelled")
                        await asyncio.wait([future], timeout=1)
                        if future.done():
                            if not future.result():
                                raise AccessError("cancelled")
                            return
                    raise AccessError("manual_timeout")
                finally:
                    confirmations.pop(token, None)

            if data.capture and (request.headers.get("x-evidence") != "1" or
                                 request.headers.get("sec-fetch-site", "same-origin") != "same-origin"):
                raise HTTPException(403)
            url = DEMO if data.demo else data.url.strip()
            if data.demo and any(p not in DEMO_PATHS for p in data.paths):
                raise ValueError("Unknown demo page")
            urls = targets(url, data.paths)
            images = {} if data.capture else None
            result = await asyncio.wait_for(scan(url, data.demo, data.demo_language, data.policy_url.strip(),
                                                 data.revised, images=images, restrict_origin=bool(urls), stage=stage,
                                                 assist=confirm if data.assisted else None,
                                                 policy_only=data.policy_only), 245 if data.assisted else 65)
            report = finish(result, data.jurisdictions)
            if not data.policy_only and not data.assisted:
                report["page_scope"] = scope(url, data.paths, data.policy_url.strip(), data.demo_language if data.demo else "")
            limited = result.get("policy", {}).get("error") == "http_429"
            for path, target in zip(data.paths, urls):
                if token in progress:
                    progress[token]["index"] += 1
                    stage("start")
                item = {"path": path}
                report.setdefault("pages", []).append(item)
                if limited:
                    item["error"] = "rate_skipped"
                    continue
                try:
                    child = await asyncio.wait_for(scan(target, data.demo, data.demo_language,
                        revised=data.revised, demo_path=path, images=images, restrict_origin=True, stage=stage), 55)
                except (ValueError, Error, TimeoutError) as exc:
                    item["error"] = reason(exc)
                    limited = item["error"] == "http_429"
                    continue
                limited = child["policy"].get("error") == "http_429"
                item["report"] = finish(child, data.jurisdictions)
                item["consistency"] = consistency(report, child)
            if any("report" not in i or i["report"].get("partial") for i in report.get("pages", [])):
                report["partial"] = True
            response = signed(report)
            rejection.remember(token, url, report)
            if images is None:
                return response
            return JSONResponse({"report": response.body.decode(), "images": images},
                                headers={"Cache-Control": "no-store", "X-Review": response.headers["X-Review"]})
        except (ValueError, Error, TimeoutError) as exc:
            raise HTTPException(400 if isinstance(exc, ValueError) else 502, reason(exc)) from None
        finally:
            progress.pop(token, None)


@app.get("/model")
def model():
    return {"enabled": bool(MODEL)}


@app.get("/models")
async def models():
    try:
        sizes = await inventory(with_sizes=True)
        return {"models": list(sizes), "sizes": sizes, "default": MODEL}
    except (ValueError, KeyError, TypeError, AttributeError, httpx.HTTPError):
        raise HTTPException(503, "Ollama unavailable")


@app.post("/insight")
async def insight(passage: Passage, selected: str = Query(min_length=1, max_length=160)):
    try:
        return await asyncio.wait_for(local_analysis(passage, selected), 50)
    except (ValueError, KeyError, TypeError, AttributeError, httpx.HTTPError, TimeoutError):
        raise HTTPException(503, "Local analysis unavailable")


@app.post("/interpret")
async def interpret_quote(passage: Passage, selected: str = Query("", max_length=160)):
    if INSTRUCTION.search(passage.quote):
        raise HTTPException(422, "摘录含疑似指令，请人工复核")
    if not (selected or MODEL):
        raise HTTPException(503, "未启用本地模型")
    try:
        await inventory(selected or MODEL)
        result = gate(passage, await interpret(passage, selected or MODEL))
        if result["decision"] == "suggest" and caution(passage.quote):
            result.update(decision="uncertain", stance=None, evidence=passage.quote)
        return result
    except (ValueError, KeyError, TypeError, AttributeError, httpx.HTTPError):
        raise HTTPException(502, "模型不可用或引用无法核对，已保留原始证据")

def finish(result, jurisdictions):
    result["legal_review"] = review(result["policy"], jurisdictions)
    result["version"] = app.version
    result["comparison"] = compare(result)
    if result.get("mode") != "pdf" and (result.get("mode") == "notice" or result["comparison"].get("coverage") != "extracted"):
        result["partial"] = True
    result["overview"] = overview(result)
    return result


@app.post("/pdf")
async def pdf(request: Request, regions: str = Query("AU,EU,CN", max_length=8)):
    selected = regions.split(",") if regions else []
    if set(selected) - {"AU", "EU", "CN"}:
        raise HTTPException(422, "regions")
    if request.headers.get("content-type") != "application/pdf":
        raise HTTPException(415, "invalid")
    if slot.locked():
        raise HTTPException(429, "busy")
    async with slot:
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > MAX_BYTES:
                raise HTTPException(413, "size")
            data.extend(chunk)
        try:
            return signed(finish(await document_report(bytes(data)), selected))
        except ValueError as exc:
            raise HTTPException(422, str(exc))


# One ephemeral desktop observation, controlled by a random per-tab capability.

sessions = {}


class ConsentCommand(BaseModel):
    audit_token: str = Field(default="", pattern=r"^(?:[a-f0-9]{32})?$")
    follow_path: str = Field(default="", max_length=256)
    token: str = Field(pattern=r"^[a-f0-9]{32}$")
    action: Literal["start", "poll", "accept", "reject", "cancel"]
    url: str = Field(default="", max_length=2048)


async def observe_choice(url, job):
    try:
        async with slot:
            job["report"] = await asyncio.wait_for(consent_run(url, job), 315)
            if job["report"].get("technical_checks") is not None and job["report"].get("manual_choice") == "reject":
                rejection.correlate(job["report"], url, job["audit_token"])
            job["stamp"] = projects.stamp(url, job["report"])
            job["state"] = "done"
    except (Error, TimeoutError, ValueError, OSError):
        job["state"] = "failed"


@app.post("/consent")
async def consent(data: ConsentCommand, request: Request):
    if request.headers.get("origin") != str(request.base_url).rstrip("/"):
        raise HTTPException(403)
    job = sessions.get(data.token)
    if data.action == "start":
        if slot.locked() or any(not j["task"].done() for j in sessions.values()):
            raise HTTPException(429)
        try:
            targets(data.url.strip(), [data.follow_path] if data.follow_path else [])
        except ValueError:
            raise HTTPException(422, "follow_path")
        sessions.clear()
        job = sessions[data.token] = dict(state="loading", event=asyncio.Event(),
                                          follow_path=data.follow_path, extended=True, audit_token=data.audit_token)
        job["task"] = asyncio.create_task(observe_choice(data.url.strip(), job))
        asyncio.get_running_loop().call_later(360, sessions.pop, data.token, None)
    elif not job:
        raise HTTPException(404)
    elif data.action == "cancel":
        job["task"].cancel()
        job["state"] = "cancelled"
    elif data.action != "poll":
        if job["state"] != "ready":
            raise HTTPException(409)
        job.update(choice=data.action, state="measuring")
        job["event"].set()
    return dict(state=job["state"], phase=job.get("phase"), report=job.get("report"), stamp=job.get("stamp"))
