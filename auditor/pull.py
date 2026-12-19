"""Proxy a user-requested Ollama pull. Only fixed tags and local endpoints."""
import json

import httpx

from .local_ai import ollama_api

MODELS = ("qwen3:4b", "qwen2.5:1.5b")
MAX_LINE = 16 * 1024


def _event(phase, completed=0, total=0, **fields):
    return dict(phase=phase, completed=completed, total=total, **fields)


async def _lines(response):
    """Bound a partial NDJSON record even when a peer never sends a newline."""
    pending = bytearray()
    async for chunk in response.aiter_bytes():
        for index, part in enumerate(chunk.split(b"\n")):
            if index:
                if pending.strip():
                    yield json.loads(pending)
                pending.clear()
            if len(pending) + len(part) > MAX_LINE:
                raise ValueError
            pending.extend(part)
    if pending.strip():
        yield json.loads(pending)


def _progress(record, layers):
    if not isinstance(record, dict):
        raise ValueError
    if "error" in record:
        return _event("error", error="failed")
    status = record.get("status")
    if not isinstance(status, str) or not status.strip():
        raise ValueError
    if status == "success":
        return _event("done")
    if status.startswith("verifying"):
        return _event("verifying")
    if status.startswith(("writing manifest", "removing unused", "removing any unused",
                          "couldn't remove unused layers")):
        return _event("finishing")
    if status == "pulling manifest":
        return _event("starting")
    if status.startswith(("pulling ", "downloading")) or "digest" in record:
        # Ollama reports each layer separately. Do not add partial totals across layers.
        key = record.get("digest") or status
        if not isinstance(key, str) or len(key) > 256:
            raise ValueError
        if key not in layers and len(layers) >= 256:
            raise ValueError
        layer = layers.setdefault(key, len(layers) + 1)
        completed, total = record.get("completed", 0), record.get("total", 0)
        if any(type(n) is not int or not 0 <= n < 2**53 for n in (completed, total)):
            raise ValueError
        if total and completed > total:
            raise ValueError
        return _event("downloading", completed, total, layer=layer)
    raise ValueError


async def pull(model, transport=None):
    """Yield safe per-layer progress. A terminal event follows stream cleanup."""
    if model not in MODELS:
        yield _event("error", error="model")
        return
    layers = {}
    timeout = httpx.Timeout(120, connect=5, write=10, pool=5)
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=timeout, transport=transport,
                                     follow_redirects=False) as client:
            async with client.stream("POST", ollama_api() + "pull",
                                     json={"model": model, "stream": True}) as response:
                response.raise_for_status()
                async for record in _lines(response):
                    event = _progress(record, layers)
                    if event["phase"] in ("error", "done"):
                        break
                    yield event
                else:
                    event = _event("error", error="interrupted")
    except (httpx.TimeoutException, TimeoutError):
        event = _event("error", error="timeout")
    except httpx.ConnectError:
        event = _event("error", error="offline")
    except (httpx.ReadError, httpx.RemoteProtocolError):
        event = _event("error", error="interrupted")
    except (httpx.HTTPError, OSError):
        event = _event("error", error="failed")
    except (ValueError, RecursionError):
        event = _event("error", error="invalid")
    yield event
