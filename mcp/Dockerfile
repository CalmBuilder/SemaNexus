# @Time    : 2026/12/02 11:44
# @Author  : zhanglp8181
# @File    : Dockerfile
# @Software: PyCharm
# SPDX-License-Identifier: Apache-2.0

# ---------------------------------------------------------------------------
# SemaNexus MCP server image
# ---------------------------------------------------------------------------
# Build (from /mcp):  docker build -t semanexus/mcp:latest .
# Run:                docker run --rm -p 3003:3003 \
#                         -e SEMANEXUS_API_URL=https://semanexus.example.com \
#                         -e SEMANEXUS_MCP_PUBLIC_URL=https://mcp.example.com \
#                         semanexus/mcp:latest
#
# Separate from the FastAPI image: semanexus-mcp talks to SemaNexus over HTTP and must
# not pull the backend's database drivers or model stack.
# ---------------------------------------------------------------------------

# The image ships uv's managed CPython, and each uv release only knows the
# patch releases that existed when it was cut, so bump both together. 3.12.16
# needs uv >= 0.13; the build fails if uv cannot install the pinned version.
ARG PYTHON_VERSION=3.12.16
ARG UV_VERSION=0.13.7
ARG BASE_IMG=ubuntu
ARG BASE_IMG_TAG=22.04

############################
# Stage 1: builder
############################
FROM $BASE_IMG:$BASE_IMG_TAG AS builder

ARG PYTHON_VERSION
ARG UV_VERSION

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_INSTALL_DIR=/opt/python

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
 && rm -rf /var/lib/apt/lists/*

RUN curl -LsSf "https://astral.sh/uv/${UV_VERSION}/install.sh" \
        -o /tmp/install-uv.sh \
 && env UV_UNMANAGED_INSTALL=/usr/local/bin sh /tmp/install-uv.sh \
 && rm /tmp/install-uv.sh

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY semanexus_mcp/ ./semanexus_mcp/

RUN --mount=type=cache,target=/root/.cache/uv \
    uv python install "${PYTHON_VERSION}" \
 && uv sync --frozen --no-dev

############################
# Stage 2: runtime
############################
FROM $BASE_IMG:$BASE_IMG_TAG AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}" \
    SEMANEXUS_MCP_HOST=0.0.0.0 \
    SEMANEXUS_MCP_PORT=3003

# The pinned base image predates later Ubuntu security fixes (libssl3, gpgv,
# ...), so apply them before installing anything on top.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && apt-get install -y --no-install-recommends \
        ca-certificates \
        tini \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 1000 semanexus \
 && useradd  --system --uid 1000 --gid semanexus --home /app --shell /usr/sbin/nologin semanexus

WORKDIR /app

COPY --from=builder /opt/python /opt/python
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder --chown=semanexus:semanexus /app /app

# License and attribution files (OSRB): see CONTAINER_THIRD_PARTY_NOTICES.md.
COPY LICENSE THIRD_PARTY_NOTICES.md CONTAINER_THIRD_PARTY_NOTICES.md /licenses/

USER semanexus

EXPOSE 3003

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import socket,os,sys; p=int(os.environ.get('SEMANEXUS_MCP_PORT','3003')); s=socket.create_connection(('127.0.0.1',p),3); s.close()"

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["semanexus-mcp"]
