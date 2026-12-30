FROM python:3.13-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/opt/browsers
WORKDIR /app
COPY requirements-lock.txt ./
RUN python -m pip install --no-cache-dir -r requirements-lock.txt
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 fonts-noto-cjk \
    && python -m playwright install-deps chromium \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 auditor \
    && install -d -m 700 -o auditor -g auditor /app/reports
RUN python -m playwright install --only-shell chromium
COPY auditor/ auditor/
COPY LICENSE NOTICE ./
USER auditor
ENV AUDITOR_BROWSER=chromium
EXPOSE 8769
HEALTHCHECK --interval=15s --timeout=4s --start-period=5s --retries=3 \
  CMD ["python","-c","from urllib.request import urlopen; urlopen('http://127.0.0.1:8769/health', timeout=3).close()"]
CMD ["python","-m","uvicorn","auditor.app:app","--host","0.0.0.0","--port","8769","--no-access-log","--no-proxy-headers"]
