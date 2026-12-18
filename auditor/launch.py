"""Native loopback launcher. Docker runs Uvicorn directly."""
import argparse
import errno
import os
import socket
import threading
import time
import webbrowser

import uvicorn
from playwright.sync_api import Error, sync_playwright

from auditor.app import app
from auditor.scan import browser_options

HOST = "127.0.0.1"


def check_browser():
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(**browser_options(), chromium_sandbox=True, timeout=10000)
            browser.close()
        return True
    except (Error, OSError) as exc:
        print("Website scans unavailable. Check the browser files and sandbox. PDF still works.", flush=True)
        print(str(exc) if os.getenv("AUDITOR_DIAGNOSTICS") == "1" else str(exc).splitlines()[0])
        return False


def reserve(sock, port=8769):
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        sock.bind((HOST, port))
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE and getattr(exc, "winerror", None) != 10013:
            raise
        sock.bind((HOST, 0))
        print(f"Port {port} busy. Using a free local port.")
    return sock.getsockname()[1]


def ready(server, url, auto):
    for _ in range(600):
        if server.should_exit:
            return
        if server.started:
            print(f"Open {url}  |  Ctrl+C to stop", flush=True)
            if auto:
                try:
                    if webbrowser.open(url):
                        return
                except (OSError, webbrowser.Error):
                    pass
                print("Open the link above in your browser.", flush=True)
            return
        time.sleep(.05)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    import pypdf
    print(app.title, app.version, "| PDF", pypdf.__version__, flush=True)
    app.state.browser_ready = check_browser()
    if app.state.browser_ready:
        print("Browser OK", flush=True)
    if args.check:
        return
    with socket.socket() as sock:
        port = reserve(sock)
        server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=port, access_log=False))
        threading.Thread(target=ready, args=(server, f"http://{HOST}:{port}/", not args.no_browser),
                         daemon=True).start()
        server.run(sockets=[sock])
        if not server.started:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
