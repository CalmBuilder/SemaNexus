#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
#
# Run the backend test suite against a disposable Postgres.
#
#   dev_tools/run_tests.sh [pytest args...]   # default: semanexus dev_tools -q
#   dev_tools/run_tests.sh --down             # remove the test database container
#
# Starts a pgvector container (no volume, own credentials, port 5433) so it never
# collides with the dev database, applies migrations, then runs pytest with the
# `kumo` extra installed. The container stays up between runs for speed.
set -euo pipefail
cd "$(dirname "$0")/.."

NAME=semanexus-test-pg
LABEL=io.semanexus.disposable-test
container=$(docker ps -aq --no-trunc --filter "name=^/${NAME}$")
if [[ -n "$container" ]]; then
  [[ "$(docker inspect --format '{{ index .Config.Labels "io.semanexus.disposable-test" }}' "$container")" == true ]] || { echo "Container name in use: $NAME" >&2; exit 1; }
fi
PORT=5433

if [[ "${1:-}" == "--down" ]]; then
  if [[ -n "$container" ]]; then docker rm -fv "$container" >/dev/null; fi
  echo "removed $NAME"
  exit 0
fi

# Fixed throwaway credentials, deliberately independent of .env.
export PYTHON_DOTENV_DISABLED=1
export POSTGRES_USER=testuser POSTGRES_PASSWORD=testpass123
export POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=$PORT POSTGRES_DATABASE=semanexus_test

if [[ -n "$container" ]]; then
  docker start "$container" >/dev/null
else
  # Bind to loopback only: the credentials above are public.
  container=$(docker run -d --label "$LABEL=true" --name "$NAME" \
    -e POSTGRES_USER="$POSTGRES_USER" -e POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
    -e POSTGRES_DB="$POSTGRES_DATABASE" -p "127.0.0.1:$PORT:5432" pgvector/pgvector:pg17)
fi

[[ "$(docker port "$container" 5432/tcp)" == "127.0.0.1:$PORT" ]] || exit 1

# The image restarts once during init, so require several consecutive successful
# real connections rather than a single pg_isready.
ok=0
for _ in $(seq 60); do
  if docker exec "$container" psql -U "$POSTGRES_USER" -d "$POSTGRES_DATABASE" -tAc 'select 1' >/dev/null 2>&1; then
    ok=$((ok + 1)); [[ $ok -ge 3 ]] && break
  else
    ok=0
  fi
  sleep 1
done
[[ $ok -ge 3 ]] || { echo "Postgres in $NAME did not become ready" >&2; exit 1; }

# Only use the disposable databases, including for history and graph tests.
export SEMANEXUS_HISTORY_TEST_DATABASE_URL="postgresql://$POSTGRES_USER:$POSTGRES_PASSWORD@$POSTGRES_HOST:$PORT/semanexus_history_test"
if ! docker exec "$container" psql -U "$POSTGRES_USER" -d postgres -Atc \
    "SELECT 1 FROM pg_database WHERE datname = 'semanexus_history_test'" | grep -qx 1; then
  docker exec "$container" createdb -U "$POSTGRES_USER" semanexus_history_test
fi
export CONNECTION_STRINGS=""
uv run --locked --extra kumo python -m dev_tools.fixtures.seed_fixtures
uv run --locked --extra kumo alembic upgrade head >/dev/null
CONNECTION_STRINGS="postgresql://$POSTGRES_USER:$POSTGRES_PASSWORD@$POSTGRES_HOST:$PORT/pagila,sqlite:///$PWD/dev_tools/fixtures/sql/chinook.sqlite" \
  uv run --locked --extra kumo python -m dev_tools.fixtures.seed_graph_fixture --reset
if [[ $# -eq 0 ]]; then set -- semanexus dev_tools -q -rs; fi
exec uv run --locked --extra kumo pytest -p no:cacheprovider "$@"
