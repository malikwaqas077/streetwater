# Stage 1: build the React front end
FROM node:22-slim AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Python API serving the built front end. ANTHROPIC_API_KEY is optional: without it, rules answer.
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/ ./
RUN uv sync --frozen --no-dev
COPY --from=web /app/frontend/dist /app/frontend/dist
RUN useradd -m app && mkdir -p /app/backend/var && chown app /app/backend/var
USER app
ENV PATH="/app/backend/.venv/bin:$PATH" STREETWATER_BASE_PATH=/streetwater
EXPOSE 8522
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8522/streetwater/api/health')"
CMD ["uvicorn", "streetwater.api:app", "--host", "0.0.0.0", "--port", "8522"]
