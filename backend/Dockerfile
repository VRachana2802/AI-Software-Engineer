FROM python:3.12-slim AS base

# git is required at runtime: the Repository Analyzer agent shells out to
# it (via GitPython) to clone target repositories for analysis.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data/repos /app/data/indexes

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run migrations then start the API server. In Kubernetes this is split
# into an initContainer (migrations) + the main container (uvicorn) --
# see deployment/k8s/backend-deployment.yaml.
CMD ["sh", "-c", "python -m alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
