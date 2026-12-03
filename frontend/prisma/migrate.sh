#!/bin/sh
# @Time    : 2026/12/02 11:44
# @Author  : zhanglp8181
# @File    : migrate.sh
# @Software: PyCharm
# SPDX-License-Identifier: Apache-2.0

# Guarded Prisma schema sync for the `frontend-migrate` Helm hook.
#
# Runs from /app/migrate, where the image ships the Prisma CLI plus
# prisma.config.ts (datasource url) and prisma/schema.prisma.
#
# Why the guard: conversation_analytics gained a REQUIRED user_id column.
# `prisma db push` cannot add a NOT NULL column to a table that already holds
# rows, so a DB seeded before the column existed makes the push fail with
# "Added the required column `user_id` ... without a default value". Those
# pre-feature rows have no user to attribute them to, so we drop them once.
#
# The cleanup is idempotent: it only fires when conversation_analytics exists
# WITHOUT user_id, so it is a no-op on fresh installs (table absent) and on
# every deploy after the column has been added. The cleanup touches only
# `frontend`. Prisma reconciles `frontend` and `frontend_i18n`; the latter keeps
# message flags separate so an older release can run db push without dropping them.
# Neither schema operation touches `public` or `vdb`.
set -eu

say() {
  if [ "${SEMANEXUS_LOCALE:-zh-CN}" = "en" ]; then
    printf '%s\n' "$2"
  else
    printf '%s\n' "$1"
  fi
}

# Both subcommands read the schema path and datasource url from
# prisma.config.ts (shipped alongside this script in /app/migrate). Prisma 7's
# `db execute` has no --schema flag; it takes the datasource from the config.
PRISMA="node node_modules/prisma/build/index.js"

# The connection's default schema must exist before the first push. Explicitly
# create both Prisma-owned schemas so ownership is visible and deterministic.
say "迁移：确保 frontend 和 frontend_i18n 架构存在..." "migrate: ensuring the frontend and frontend_i18n schemas exist..."
$PRISMA db execute --stdin <<'SQL'
CREATE SCHEMA IF NOT EXISTS frontend;
CREATE SCHEMA IF NOT EXISTS frontend_i18n;
SQL

if [ "${FRONTEND_MIGRATION_PRESERVE_ANALYTICS:-0}" = "1" ]; then
  # Developer modes must not introduce the legacy data-cleanup behaviour.
  # Prisma's normal db push below refuses an unsafe required-column change.
  say "迁移：保留旧版统计数据；如果无法安全更新结构，迁移将停止。" "migrate: preserving legacy analytics; unsafe schema changes will fail."
else
  say "迁移：检查 conversation_analytics 是否为旧版结构..." "migrate: checking conversation_analytics for the pre-user_id schema..."
  $PRISMA db execute --stdin <<'SQL'
DO $$
DECLARE
  stale_rows bigint;
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.tables
    WHERE table_schema = 'frontend' AND table_name = 'conversation_analytics'
  ) AND NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema = 'frontend'
      AND table_name = 'conversation_analytics'
      AND column_name = 'user_id'
  ) THEN
    SELECT count(*) INTO stale_rows FROM frontend.conversation_analytics;
    RAISE NOTICE 'conversation_analytics is missing user_id; truncating % pre-feature row(s) so the required column can be added', stale_rows;
    TRUNCATE TABLE frontend.conversation_analytics;
  END IF;
END $$;
SQL
fi

say "迁移：运行 prisma db push..." "migrate: running prisma db push..."
exec $PRISMA db push
