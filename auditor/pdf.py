"""Text-only PDF reading in a short-lived worker. No files are persisted."""
import asyncio
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import sys

from .policy import analyze
from .services import classify

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 100
LIMIT = 50000


def extract(data):
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise ValueError("encrypted")
    if len(reader.pages) > MAX_PAGES:
        raise ValueError("pages")
    lines, starts, empty = [], [], []
    length = 0
    truncated = False
    for number, page in enumerate(reader.pages, 1):
        text = (page.extract_text() or "").strip()
        if not text:
            empty.append(number)
            continue
        space = LIMIT - length - bool(lines)
        if space <= 0:
            truncated = True
            break
        starts.append([len(lines)+1, number])
        part = text[:space].splitlines()
        length += len(part) - 1 + sum(map(len, part)) + bool(lines)
        lines.extend(part)
        if len(text) > space:
            truncated = True
            break
    if not lines:
        raise ValueError("no_text")
    return dict(text="\n".join(lines), page_starts=starts, pages=len(reader.pages),
                empty_pages=empty, truncated=truncated)


def worker_args():
    return ["--pdf-worker"] if getattr(sys, "frozen", False) else ["-m", "auditor.pdf"]


async def read_pdf(data):
    if not data.startswith(b"%PDF-") or len(data) > MAX_BYTES:
        raise ValueError("invalid")
    proc = await asyncio.create_subprocess_exec(
        sys.executable, *worker_args(), stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    try:
        output, _ = await asyncio.wait_for(proc.communicate(data), 18)
    except TimeoutError:
        raise ValueError("timeout")
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    if proc.returncode:
        raise ValueError("invalid")
    result = json.loads(output)
    if "error" in result:
        raise ValueError(result["error"])
    result.update(analyze(result["text"]))
    result.update(status="候选正文待核对", selection="pdf", file_sha256=sha256(data).hexdigest())
    return result


async def document_report(data):
    return dict(mode="pdf", demo=False, started_utc=datetime.now(timezone.utc).isoformat(),
                policy=await read_pdf(data), services=classify([]), third_party_attempts=[],
                cookies=[], review=[], limits="仅分析文档文本，未访问网站或观测浏览器行为。")


def worker():
    if sys.platform != "win32":
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (12, 12))
    try:
        result = extract(sys.stdin.buffer.read(MAX_BYTES + 1))
    except Exception as exc:
        reason = str(exc)
        result = {"error": reason if reason in ("encrypted", "pages", "no_text") else "invalid"}
    print(json.dumps(result))


if __name__ == "__main__":
    worker()
