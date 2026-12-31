# ap-agent: the invoice exception service as a container image
FROM docker.io/library/python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

# dependencies first: this layer stays cached until requirements.txt changes
COPY requirements.txt .
RUN pip install -r requirements.txt

# then the code and the policies
COPY ap_agent/ ./ap_agent/
COPY policies/ ./policies/
RUN chmod -R a+rX /app && useradd --uid 1001 --no-create-home agent

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} AP_ERP_DB=/tmp/erp.db

USER agent
EXPOSE 8010
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8010/health', timeout=2)"]
CMD ["uvicorn", "ap_agent.api:app", "--host", "0.0.0.0", "--port", "8010"]
