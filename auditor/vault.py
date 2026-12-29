"""Single-user encrypted store. SQLite runs in memory while a vault is open."""
from contextlib import closing, contextmanager
import os
from pathlib import Path
import secrets
import sqlite3
import tempfile

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from filelock import FileLock

from . import history

router = APIRouter(prefix="/vault", dependencies=[Depends(history.local)])
STORE = b"APAstore1"
BACKUP = b"APAbackup1"
LIMIT = 128 * 1024 * 1024
_session = None


def exclusive():
    path = history.DB
    path.parent.mkdir(exist_ok=True, mode=0o700)
    return FileLock(str(path) + ".lock", timeout=10, is_singleton=True)


def encrypted():
    if not history.DB.exists():
        return False
    with history.DB.open("rb") as src:
        return src.read(len(STORE)) == STORE


def derive(password, salt):
    return Scrypt(salt=salt, length=32, n=2**16, r=8, p=2).derive(password)


def seal(data, magic, salt, key):
    header = magic + salt
    nonce = secrets.token_bytes(12)
    return header + nonce + AESGCM(key).encrypt(nonce, data, header)


def decrypt(blob, magic, password=None):
    pos = len(magic) + 16
    if not blob.startswith(magic) or len(blob) < pos + 28:
        raise HTTPException(422, "invalid_file")
    salt = blob[len(magic):pos]
    if password is None:
        if not _session or _session[:2] != (history.DB, salt):
            raise HTTPException(423, "locked")
        key = _session[2]
    else:
        key = derive(password, salt)
    try:
        return AESGCM(key).decrypt(blob[pos:pos+12], blob[pos+12:], blob[:pos]), salt, key
    except InvalidTag:
        raise HTTPException(422, "invalid_file") from None


def replace(blob):
    path = history.DB
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(blob)
            tmp.flush()
            os.fsync(tmp.fileno())
        except OSError:
            tmp.close()
            name.unlink(missing_ok=True)
            raise
    try:
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def configure(db):
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA secure_delete=ON")
    db.execute("""CREATE TABLE IF NOT EXISTS snapshots (
        id TEXT PRIMARY KEY, started TEXT, kind TEXT, host TEXT, body BLOB)""")


@contextmanager
def connection():
    with exclusive():
        secure = encrypted()
        if not secure:
            history.DB.touch(mode=0o600, exist_ok=True)
        with closing(sqlite3.connect(":memory:" if secure else history.DB)) as db:
            if secure:
                data, salt, key = decrypt(history.DB.read_bytes(), STORE)
                db.deserialize(data)
            with db:
                configure(db)
                yield db
            if secure:
                result = db.serialize()
                if result != data:
                    replace(seal(result, STORE, salt, key))


@router.get("")
def status():
    with exclusive():
        secure = encrypted()
        if secure:
            with history.DB.open("rb") as src:
                src.seek(len(STORE))
                salt = src.read(16)
        return {"encrypted": secure, "locked": secure and not (_session and _session[:2] == (history.DB, salt))}


@router.post("/lock")
def lock():
    global _session
    with exclusive():
        _session = None
    return {"ok": True}


def snapshot():
    from .projects import setup
    with history.database() as db:
        setup(db)
        db.commit()
        return db.serialize()


def validate(data, restore=False):
    from .projects import setup
    try:
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(data)
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA temp_store=MEMORY")
            if db.execute("PRAGMA integrity_check").fetchone() != ("ok",) or db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError
            if restore:
                with closing(sqlite3.connect(":memory:")) as clean:
                    configure(clean)
                    setup(clean)
                    sql = "SELECT name,sql FROM sqlite_master WHERE type IN ('table','trigger','view') ORDER BY name"
                    def schema(conn):
                        return [(name, stmt) for name, stmt in conn.execute(sql)]
                    # Only migrate complete known historical schemas.
                    # Older backups may predate per-finding review records.
                    expected = schema(clean)
                    if not any(name == "finding_reviews" for name, _ in schema(db)):
                        expected = [pair for pair in expected if pair[0] != "finding_reviews"]
                    before_delivery = [pair for pair in expected if pair[0] != "client_delivery"]
                    previous = [pair for pair in before_delivery if pair[0] not in ("correspondence", "supporting_files")]
                    if schema(db) == previous:
                        from .correspondence import tables
                        tables(db)
                    if schema(db) == before_delivery:
                        from .governance import delivery_table
                        delivery_table(db)
                    if schema(db) == expected:
                        history.review_table(db)
                    if schema(clean) != schema(db):
                        raise ValueError
                for (key,) in db.execute("SELECT id FROM snapshots"):
                    history.read(db, key)
                db.execute("UPDATE projects SET days=0,due=NULL")
                db.execute("UPDATE grants SET enabled=0")
                db.commit()
                return db.serialize()
    except (ValueError, sqlite3.Error, AttributeError):
        raise HTTPException(422, "invalid_file") from None


def operate(action, password, blob):
    global _session
    with exclusive():
        if action == "unlock":
            if not encrypted():
                raise HTTPException(409)
            data, salt, key = decrypt(history.DB.read_bytes(), STORE, password)
            validate(data)
        else:
            salt = secrets.token_bytes(16)
            key = derive(password, salt)
            if action == "backup":
                data = snapshot()
                if len(data) + 64 > LIMIT:
                    raise HTTPException(413)
                return Response(seal(data, BACKUP, salt, key), media_type="application/octet-stream",
                                headers={"Cache-Control": "no-store"})
            if action == "restore":
                if len(blob) > LIMIT:
                    raise HTTPException(413)
                if encrypted():
                    raise HTTPException(409, "not_empty")
                if history.DB.exists():
                    with closing(sqlite3.connect(history.DB)) as db:
                        for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                            if db.execute('SELECT 1 FROM "' + name.replace('"','""') + '" LIMIT 1').fetchone():
                                raise HTTPException(409, "not_empty")
                data = validate(decrypt(blob, BACKUP, password)[0], restore=True)
            elif action == "enable":
                if encrypted():
                    raise HTTPException(409)
                data = snapshot()
            else:
                raise HTTPException(404)
            validate(data)
            if any(Path(str(history.DB)+suffix).exists() for suffix in ("-journal","-wal","-shm")):
                raise HTTPException(409, "busy")
            replace(seal(data, STORE, salt, key))
        _session = (history.DB, salt, key)
    return {"ok": True}


@router.post("/{action}")
async def command(action: str, request: Request):
    from starlette.concurrency import run_in_threadpool
    if action not in {"enable", "unlock", "backup", "restore"}:
        raise HTTPException(404)
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > (LIMIT + 1025 if action == "restore" else 1025):
            raise HTTPException(413)
        body.extend(chunk)
    password, sep, blob = bytes(body).partition(b"\n")
    if not 12 <= len(password) <= 1024 or not password.strip() or bool(sep) != (action == "restore"):
        raise HTTPException(422, "password")
    try:
        return await run_in_threadpool(operate, action, password, blob)
    except (OSError, sqlite3.Error):
        raise HTTPException(503, "storage") from None
