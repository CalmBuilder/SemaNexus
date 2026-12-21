# @Time    : 2026/12/02 11:44
# @Author  : zhanglp8181
# @File    : Makefile
# @Software: PyCharm
# SPDX-License-Identifier: Apache-2.0

# ---------------------------------------------------------------------------
# SemaNexus image build / publish helpers
# ---------------------------------------------------------------------------
# These targets wrap the `docker buildx build` invocations needed to build
# the backend and frontend images and (optionally) push them to a container
# registry. See `DEPLOYMENT.md` for the full deploy story;
# this file only covers building and publishing the images.
#
# Common flow (one-time):
#
#   make login REGISTRY_HOST=registry.example.com
#   make build REGISTRY=registry.example.com/your-team
#   make publish REGISTRY=registry.example.com/your-team
#
# Variables (override on the command line):
#
#   REGISTRY        Registry path, e.g. registry.example.com/your-team
#                   (required for `publish*` targets)
#   TAG             Image tag. Defaults to `git describe`.
#   PYTHON_API_URL  Backend URL baked into the frontend's Next.js rewrites
#                   at build time. Defaults to http://semanexus:3001
#                   (matches the in-cluster service the helm chart creates).
#   PLATFORMS       Comma-separated platforms for multi-arch publish.
#                   Defaults to linux/amd64,linux/arm64.
# ---------------------------------------------------------------------------

REGISTRY       ?=
REGISTRY_HOST  ?=
TAG            ?= $(shell git describe --tags --always --dirty 2>/dev/null || echo dev)
PYTHON_API_URL ?= http://semanexus:3001
PLATFORMS      ?= linux/amd64,linux/arm64
SEMANEXUS_LOCALE ?= zh-CN

BACKEND_IMAGE  := semanexus/server
FRONTEND_IMAGE := semanexus/web

# --tag prefix. Plain image name when REGISTRY is empty (local builds);
# fully-qualified when REGISTRY is set (publish builds).
ifeq ($(REGISTRY),)
  BACKEND_REF  := $(BACKEND_IMAGE):$(TAG)
  FRONTEND_REF := $(FRONTEND_IMAGE):$(TAG)
else
  BACKEND_REF  := $(REGISTRY)/$(BACKEND_IMAGE):$(TAG)
  FRONTEND_REF := $(REGISTRY)/$(FRONTEND_IMAGE):$(TAG)
endif

.PHONY: help login builder build build-frontend publish publish-frontend

help:
ifeq ($(SEMANEXUS_LOCALE),en)
	@echo "SemaNexus image targets:"
	@echo "  make build               Build both images locally (host arch only)"
	@echo "  make build-frontend      Build frontend image locally"
	@echo "  make publish             Build + push both images (multi-arch)"
	@echo "  make publish-frontend    Build + push frontend image"
	@echo "  make login REGISTRY_HOST=...  Log in to the selected registry"
	@echo ""
	@echo "Schema targets (Alembic manages \`public\`; Prisma manages \`frontend\` and \`frontend_i18n\`):"
	@echo "  make migrate             Apply Alembic migrations (alembic upgrade head)"
	@echo "  make migrate-check       Fail if the schema has drifted from the metadata"
	@echo "  make migrate-revision m=\"...\"  Autogenerate a revision from semanexus/dal/schema.py"
	@echo
	@echo "Required for publish*: REGISTRY=registry.example.com/your-team"
	@echo "Current REGISTRY=$(REGISTRY) TAG=$(TAG)"
else
	@echo "SemaNexus 镜像目标："
	@echo "  make build               在本机构建前后端镜像（当前架构）"
	@echo "  make build-frontend      在本机构建前端镜像"
	@echo "  make publish             构建并推送前后端镜像（多架构）"
	@echo "  make publish-frontend    构建并推送前端镜像"
	@echo "  make login REGISTRY_HOST=...  登录指定镜像仓库"
	@echo ""
	@echo "数据库架构目标（Alembic 管理 \`public\`；Prisma 管理 \`frontend\` 和 \`frontend_i18n\`）："
	@echo "  make migrate             执行 Alembic 数据库迁移"
	@echo "  make migrate-check       检查数据库架构是否与元数据一致"
	@echo "  make migrate-revision m=\"...\"  从 semanexus/dal/schema.py 自动生成迁移"
	@echo
	@echo "发布时需设置 REGISTRY=registry.example.com/your-team"
	@echo "English: SEMANEXUS_LOCALE=en make help"
	@echo "当前 REGISTRY=$(REGISTRY) TAG=$(TAG)"
endif

login:
	@if [ -z "$(REGISTRY_HOST)" ]; then \
	  echo "REGISTRY_HOST is required (for example registry.example.com)."; \
	  exit 2; \
	fi
	docker login "$(REGISTRY_HOST)"

# Ensure a docker-container builder exists for multi-arch builds.
builder:
	@docker buildx inspect semanexus-builder >/dev/null 2>&1 \
	  || docker buildx create --name semanexus-builder --driver docker-container --use
	@docker buildx use semanexus-builder

build: build-frontend
	docker buildx build -t $(BACKEND_REF) --load .

build-frontend:
	docker buildx build --build-arg PYTHON_API_URL=$(PYTHON_API_URL) \
	    -t $(FRONTEND_REF) --load ./frontend

publish: require-registry builder publish-frontend
	docker buildx build --platform $(PLATFORMS) \
	    -t $(BACKEND_REF) --push .

publish-frontend: require-registry builder
	docker buildx build --platform $(PLATFORMS) \
	    --build-arg PYTHON_API_URL=$(PYTHON_API_URL) \
	    -t $(FRONTEND_REF) --push ./frontend

# Internal: fail fast if REGISTRY is missing on a publish target.
.PHONY: require-registry
require-registry:
	@if [ -z "$(REGISTRY)" ]; then \
	  if [ "$(SEMANEXUS_LOCALE)" = en ]; then \
	    echo "ERROR: REGISTRY is required for publish targets."; \
	    echo "       e.g. make publish REGISTRY=registry.example.com/your-team"; \
	  else \
	    echo "错误：发布目标需要设置 REGISTRY。"; \
	    echo "示例：make publish REGISTRY=registry.example.com/your-team"; \
	  fi; \
	  exit 2; \
	fi

# --- Schema migrations -------------------------------------------------
# Alembic manages the backend's `public` schema. Prisma separately manages the
# `frontend` and `frontend_i18n` schemas (frontend/prisma/migrate.sh).

migrate:
	uv run alembic upgrade head

# Fails when semanexus/dal/schema.py and the database disagree. Run this in CI:
# a schema change committed without its migration is invisible until deploy.
migrate-check:
	uv run alembic check

migrate-revision:
	@test -n "$(m)" || (if [ "$(SEMANEXUS_LOCALE)" = en ]; then \
	  echo 'usage: make migrate-revision m="what changed"'; \
	else \
	  echo '用法：make migrate-revision m="迁移说明"'; \
	fi >&2; exit 2)
	uv run alembic revision --autogenerate -m "$(m)"

# Backend tests against a disposable Postgres (see dev_tools/run_tests.sh).
# Pass pytest args with ARGS, e.g. make test ARGS="semanexus/dal -q".
test:
	dev_tools/run_tests.sh $(ARGS)

.PHONY: migrate migrate-check migrate-revision test


