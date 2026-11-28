# DEVOPS_SETUP.md — Docker Dev Environment

Three config files so all 6 developers can build the Next.js 15 + FastAPI + Qiskit/PennyLane/Cirq platform inside Docker on Windows, macOS, or Linux.

## 1. `Dockerfile`

```dockerfile
# Dockerfile
# syntax=docker/dockerfile:1.7

# ---------- Stage 1: build rtk (Rust Token Killer) from source ----------
# Built from source so it works on amd64 and arm64 (Apple Silicon, Windows, Linux).
FROM rust:1-slim-bookworm AS rtk-builder
RUN apt-get update \
    && apt-get install -y --no-install-recommends git pkg-config libssl-dev ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN cargo install --git https://github.com/rtk-ai/rtk --locked

# ---------- Stage 2: dev image ----------
FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIPX_HOME=/opt/pipx \
    PIPX_BIN_DIR=/usr/local/bin \
    NEXT_TELEMETRY_DISABLED=1

# System tools + Node.js 22 LTS (NodeSource)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential git curl ca-certificates gnupg openssh-client procps \
       libpq-dev sudo \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

# Python packages (platform + quantum SDKs)
RUN pip install \
    fastapi \
    "uvicorn[standard]" \
    qiskit \
    qiskit-aer \
    pennylane \
    cirq \
    sqlalchemy \
    psycopg2-binary \
    pipx

# aider-chat is isolated in its own venv (pipx) to avoid dependency conflicts
RUN pipx install aider-chat

# Node global CLIs: pnpm (package manager) + repomix (token saver)
RUN npm install -g pnpm@9 repomix

# rtk binary (Rust Token Killer)
COPY --from=rtk-builder /usr/local/cargo/bin/rtk /usr/local/bin/rtk

# Non-root user (UID 1000 matches most Linux hosts; avoids root-owned files)
ARG USERNAME=dev
ARG USER_UID=1000
ARG USER_GID=1000
RUN groupadd --gid ${USER_GID} ${USERNAME} \
    && useradd --uid ${USER_UID} --gid ${USER_GID} -m -s /bin/bash ${USERNAME} \
    && echo "${USERNAME} ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/${USERNAME} \
    && chmod 0440 /etc/sudoers.d/${USERNAME}

# Pre-create mount points so named volumes inherit correct ownership
RUN mkdir -p /workspace/apps/web/node_modules /workspace/apps/web/.next /home/${USERNAME}/.local/share/pnpm \
    && chown -R ${USERNAME}:${USERNAME} /workspace /home/${USERNAME}

USER ${USERNAME}
WORKDIR /workspace

EXPOSE 3000 8000
CMD ["sleep", "infinity"]
```

## 2. `docker-compose.yml`

```yaml
# docker-compose.yml
services:
  app:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: quantum-app
    working_dir: /workspace
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    ports:
      - "3000:3000"   # Next.js
      - "8000:8000"   # FastAPI
    environment:
      DATABASE_URL: postgresql://${POSTGRES_USER:-quantum}:${POSTGRES_PASSWORD:-quantum_dev}@db:5432/${POSTGRES_DB:-quantum}
      REDIS_URL: redis://redis:6379/0
      GEMINI_API_KEY: ${GEMINI_API_KEY:-}
      OPENROUTER_API_KEY: ${OPENROUTER_API_KEY:-}
      # Reliable hot-reload on Windows/macOS bind mounts
      WATCHPACK_POLLING: "true"
      CHOKIDAR_USEPOLLING: "true"
      WATCHFILES_FORCE_POLLING: "true"
      NEXT_TELEMETRY_DISABLED: "1"
    volumes:
      - .:/workspace:cached                                  # source code (hot reload)
      - web_node_modules:/workspace/apps/web/node_modules    # keep host OS out of node_modules
      - web_next:/workspace/apps/web/.next
      - pnpm_store:/home/dev/.local/share/pnpm
    # Starts each server only if its code exists, then keeps the container alive
    # so the dev container can always attach (even on a fresh clone).
    command:
      - bash
      - -c
      - |
        if [ -f apps/engine/main.py ]; then
          uvicorn main:app --app-dir apps/engine --host 0.0.0.0 --port 8000 --reload --reload-dir apps/engine &
        fi
        if [ -f apps/web/package.json ]; then
          (cd apps/web && pnpm install && pnpm exec next dev -H 0.0.0.0 -p 3000) &
        fi
        exec sleep infinity

  db:
    image: postgres:16-alpine
    container_name: quantum-db
    restart: unless-stopped
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-quantum}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-quantum_dev}
      POSTGRES_DB: ${POSTGRES_DB:-quantum}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-quantum} -d ${POSTGRES_DB:-quantum}"]
      interval: 5s
      timeout: 5s
      retries: 10

  redis:
    image: redis:7-alpine
    container_name: quantum-redis
    restart: unless-stopped
    command: ["redis-server", "--maxmemory", "256mb", "--maxmemory-policy", "allkeys-lru", "--appendonly", "yes"]
    ports:
      - "6379:6379"
    volumes:
      - redisdata:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 10

volumes:
  pgdata:
  redisdata:
  web_node_modules:
  web_next:
  pnpm_store:
```

## 3. `.devcontainer/devcontainer.json`

```json
// .devcontainer/devcontainer.json
{
  "name": "Quantum Learning Platform",
  "dockerComposeFile": ["../docker-compose.yml"],
  "service": "app",
  "runServices": ["app", "db", "redis"],
  "workspaceFolder": "/workspace",
  "shutdownAction": "stopCompose",
  "remoteUser": "dev",
  "forwardPorts": [3000, 8000],
  "portsAttributes": {
    "3000": { "label": "Next.js", "onAutoForward": "notify" },
    "8000": { "label": "FastAPI", "onAutoForward": "notify" }
  },
  "customizations": {
    "vscode": {
      "extensions": [
        "rooveterinaryinc.roo-cline",
        "saoudrizwan.claude-dev",
        "ms-python.python",
        "bradlc.vscode-tailwindcss"
      ],
      "settings": {
        "python.defaultInterpreterPath": "/usr/local/bin/python",
        "terminal.integrated.defaultProfile.linux": "bash",
        "files.eol": "\n",
        "editor.formatOnSave": true
      }
    }
  }
}
```
