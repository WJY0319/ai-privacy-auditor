"""Optional local onboarding. Never use a report as a diagnostic sample."""
import asyncio
from contextlib import aclosing
import json
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
import httpx
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

from .hardware import profile
from .insight import analyze
from .local_ai import Passage, installed_tags, inventory
from .pull import MODELS, pull

NO_STORE = {"Cache-Control": "no-store"}
UNAVAILABLE = (ValueError, KeyError, TypeError, AttributeError, httpx.HTTPError, OSError)
download_slot = asyncio.Lock()


def local_request(request: Request):
    headers = request.headers
    origin = headers.get("origin")
    if (headers.get("x-auditor-setup") != "1"
            or headers.get("sec-fetch-site", "same-origin") != "same-origin"
            or ((request.method == "POST" or origin) and origin != str(request.base_url).rstrip("/"))):
        raise HTTPException(403)
    mime = headers.get("content-type", "").partition(";")[0].strip().lower()
    if request.method == "POST" and mime != "application/json":
        raise HTTPException(415)


router = APIRouter(prefix="/ai", dependencies=[Depends(local_request)])


class ModelChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: str = Field(pattern=r"^[\w./:-]+$", min_length=1, max_length=160)


class Download(ModelChoice):
    confirmed: StrictBool

    @field_validator("confirmed")
    @classmethod
    def require_confirmation(cls, confirmed):
        if not confirmed:
            raise ValueError("Explicit confirmation required")
        return confirmed

    @field_validator("model")
    @classmethod
    def fixed_model(cls, model):
        if model not in MODELS:
            raise ValueError("Unsupported download")
        return model


@router.get("/device")
def device():
    return JSONResponse(profile(), headers=NO_STORE)


@router.post("/self-test")
async def self_test(choice: ModelChoice):
    sample = Passage(topic="数据保留", quote="We retain logs for 30 days.")
    start = time.monotonic()
    try:
        result = await asyncio.wait_for(analyze(sample, choice.model, exact=True), 50)
        passed = (result["decision"] == "suggest" and result["stance"] == "肯定"
                  and result["focus"] == "retention" and result["evidence"] == sample.quote)
    except UNAVAILABLE:
        raise HTTPException(503, "Local test unavailable") from None
    elapsed = round((time.monotonic() - start) * 1000)
    return JSONResponse(dict(model=choice.model, passed=passed, elapsed_ms=elapsed), headers=NO_STORE)


def line(**fields):
    return json.dumps(fields) + "\n"


async def progress(model):
    # Own the slot for exactly the lifetime of the response body. Another tab
    # must not queue a second installation after the first has finished.
    if download_slot.locked():
        yield line(phase="error", error="busy")
        return
    async with download_slot:
        try:
            if model in await installed_tags():
                yield line(phase="error", error="exists")
                return
        except UNAVAILABLE:
            yield line(phase="error", error="offline")
            return
        async with aclosing(pull(model)) as events:
            async for event in events:
                if event["phase"] == "done":
                    try:
                        await inventory(model)
                    except UNAVAILABLE:
                        yield line(phase="error", error="unverified")
                        return
                yield line(**event)


@router.post("/pull")
async def start_download(choice: Download):
    return StreamingResponse(progress(choice.model), media_type="application/x-ndjson",
                             headers=NO_STORE)
