#!/usr/bin/env bash
# @Time    : 2026/12/02 11:44
# @Author  : zhanglp8181
# @File    : setup_env.sh
# @Software: PyCharm
# SPDX-License-Identifier: Apache-2.0

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

INFRA_SERVICES="postgres pgadmin ingestion-service"
SEMANEXUS_SERVICES="semanexus semanexus-frontend"
LOCALE="${SEMANEXUS_LOCALE:-zh-CN}"

# The locale controls human-readable messages only; service names and commands
# remain unchanged for scripts and existing Compose configurations.
say() {
	if [[ "$LOCALE" == "en" ]]; then
		printf '%s\n' "$2"
	else
		printf '%s\n' "$1"
	fi
}

resolve_infra_services() {
	local services=""
	for svc in $INFRA_SERVICES; do
		services="$services $svc"
	done
	echo "${services# }"
}

# Developer modes start the backend outside Compose, so the usual frontend
# dependency gate cannot prepare Prisma's schema for them. Keep existing rows
# and let Prisma reject changes that cannot be made without data loss.
migrate_frontend_preserving_analytics() {
	say "正在准备前端数据库结构，保留旧统计数据..." "Preparing the frontend schema while preserving legacy analytics..."
	docker compose build frontend-migrate
	if ! docker compose run --rm --no-deps \
		-e FRONTEND_MIGRATION_PRESERVE_ANALYTICS=1 \
		-e "SEMANEXUS_LOCALE=$LOCALE" frontend-migrate; then
		say "前端数据库迁移失败，已跳过旧统计表的清空步骤；请检查迁移错误和旧数据。" "Frontend migration failed; the legacy analytics cleanup was skipped. Check the migration error and existing data." >&2
		return 1
	fi
}

# Tear down any previously-running SemaNexus app containers so the chosen mode
# starts from a clean slate (infra containers are left alone).
say "提示语言：中文（设置 SEMANEXUS_LOCALE=en 使用英语）" "Message language: English (set SEMANEXUS_LOCALE=zh-CN for Chinese)"
say "正在停止已有的 SemaNexus 容器（如有）：$SEMANEXUS_SERVICES" "Stopping existing SemaNexus containers (if any): $SEMANEXUS_SERVICES"
docker compose rm -sf $SEMANEXUS_SERVICES >/dev/null 2>&1 || true

if [[ " $* " =~ \ --dev\  ]]; then
	SERVICES=$(resolve_infra_services)
	say "正在启动基础服务：$SERVICES" "Starting infrastructure: $SERVICES"
	docker compose up -d --build $SERVICES
	migrate_frontend_preserving_analytics

	echo ""
	say "服务：" "Services:"
	say "  Postgres：宿主机端口请查看 POSTGRES_PORT 配置" "  Postgres:      Check POSTGRES_PORT for the host port"
	echo "  pgAdmin:       http://localhost:5050"
	say "  SemaNexus 数据接入：http://localhost:3002" "  SemaNexus ingestion: http://localhost:3002"

	echo ""
	say "在本机启动 SemaNexus：" "Start SemaNexus locally:"
	echo "  uv run python -m semanexus.server"
	exit 0
fi

if [[ " $* " =~ \ --ds\  ]]; then
	SERVICES=$(resolve_infra_services)
	# Frontend container reaches the host-side backend via host.docker.internal.
	# Override PYTHON_API_URL for both the build arg (baked into Next.js
	# rewrites) and the runtime env.
	export PYTHON_API_URL="http://host.docker.internal:3001"
	say "正在启动基础服务和前端：$SERVICES semanexus-frontend" "Starting infrastructure + semanexus-frontend: $SERVICES semanexus-frontend"
	say "（后端将在本机运行）" "(backend will run locally on the host)"
	# Keep the prior --ds behaviour: do not run the backend Alembic job here.
	# The local backend checks its own schema before serving requests.
	docker compose up -d --wait postgres
	migrate_frontend_preserving_analytics
	docker compose up -d --build --no-deps $SERVICES semanexus-frontend

	echo ""
	say "服务：" "Services:"
	say "  Postgres：宿主机端口请查看 POSTGRES_PORT 配置" "  Postgres:      Check POSTGRES_PORT for the host port"
	echo "  pgAdmin:       http://localhost:5050"
	say "  SemaNexus 前端：    http://localhost:3000" "  SemaNexus frontend:  http://localhost:3000"
	say "  SemaNexus 数据接入：http://localhost:3002" "  SemaNexus ingestion: http://localhost:3002"

	echo ""
	say "在本机启动后端：" "Start the backend locally:"
	echo "  uv sync"
	echo "  uv run python -m semanexus.server"
	say "  （也可使用 .vscode/launch.json 中的 \"Debug API\" 配置）" "  (or use the \"Debug API\" config in .vscode/launch.json)"
	say "本机后端会检查数据库版本，请按后端现有流程完成所需迁移。" "The local backend checks the database revision; follow its existing migration procedure if needed."
	exit 0
fi

# Default: full docker stack (infra + semanexus + semanexus-frontend)
SERVICES="$(resolve_infra_services) $SEMANEXUS_SERVICES"
say "正在启动全部服务：$SERVICES" "Starting full stack: $SERVICES"
docker compose up -d --build $SERVICES

echo ""
say "服务：" "Services:"
say "  Postgres：宿主机端口请查看 POSTGRES_PORT 配置" "  Postgres:      Check POSTGRES_PORT for the host port"
echo "  pgAdmin:       http://localhost:5050"
say "  SemaNexus 前端：    http://localhost:3000" "  SemaNexus frontend:  http://localhost:3000"
say "  SemaNexus 后端：    http://localhost:3001" "  SemaNexus backend:   http://localhost:3001"
say "  SemaNexus 数据接入：http://localhost:3002" "  SemaNexus ingestion: http://localhost:3002"
