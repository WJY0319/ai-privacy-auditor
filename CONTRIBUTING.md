# Contributing

Start with the built-in demo. Use synthetic policies and mocked requests in tests. Run `.venv/bin/python -m unittest -v` with Chrome installed.

For a bug report, describe the expected and observed behavior, OS, Python version and minimal synthetic input. Keep real reports, cookies and credentials private. Please report sensitive security issues privately to the maintainer.

For a new rule, link the official source, include a matching and a nonmatching test, and update the relevant rule version. Explain any changes to saved JSON and replay behavior. Keep legal judgments out of automated findings.

Contributions are accepted under Apache-2.0.

## Testing the interface

The Tests workflow runs on pushes to main and pull requests. It uses Python 3.13, Chrome and synthetic responses with no model credentials. The browser test starts a temporary loopback server. To update the README screenshot after a UI change, run `AUDITOR_CAPTURE=1 .venv/bin/python -m unittest tests.test_interface` and inspect `docs/demo.png` before committing. Use only the built-in demo for screenshots.
