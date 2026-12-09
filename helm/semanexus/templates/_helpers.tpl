{{/*
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : _helpers.tpl
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
*/}}
{{/* Common helpers */}}

{{- define "semanexus.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "semanexus.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s" .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{- define "semanexus.labels" -}}
app.kubernetes.io/name: {{ include "semanexus.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" }}
{{- end -}}

{{- define "semanexus.componentLabels" -}}
{{ include "semanexus.labels" . }}
app.kubernetes.io/component: {{ .component }}
{{- end -}}

{{- define "semanexus.componentSelectorLabels" -}}
app.kubernetes.io/name: {{ include "semanexus.name" .root }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
app.kubernetes.io/component: {{ .component }}
{{- end -}}

{{- define "semanexus.secretName" -}}
{{ include "semanexus.fullname" . }}-secrets
{{- end -}}

{{/*
Image reference for a component image map. Prefers an immutable digest when
`.digest` is set (e.g. GitOps digest-pinning), otherwise falls back to `:tag`.
Usage: {{ include "semanexus.image" .Values.backend.image }}
*/}}
{{- define "semanexus.image" -}}
{{- if .digest -}}
{{ .repository }}@{{ .digest }}
{{- else -}}
{{ .repository }}:{{ .tag }}
{{- end -}}
{{- end -}}

{{/*
Image pull secrets shared by all SemaNexus workload pods. Empty by default (local /
minikube pull public images); set `imagePullSecrets` to pull private images
from a registry that requires credentials.
*/}}
{{- define "semanexus.imagePullSecrets" -}}
{{- with .Values.imagePullSecrets }}
imagePullSecrets:
{{- toYaml . | nindent 0 }}
{{- end }}
{{- end -}}

{{/*
A Service routes only to Ready endpoints, so `nc -z` succeeds only after
each datastore's readiness probe has passed.
*/}}
{{- define "semanexus.waitForDeps" -}}
- name: wait-for-postgres
  image: busybox:1.36
  imagePullPolicy: {{ .Values.imagePullPolicy }}
  command:
    - sh
    - -c
    - |
      until nc -z postgres {{ .Values.postgres.service.port }}; do
        echo "waiting for postgres..."
        sleep 2
      done
  {{- include "semanexus.initResources" . | nindent 2 }}
{{- end -}}

{{/*
Init container that blocks until the Prisma objects needed by this release exist.
The frontend needs `frontend.user` for seed-admin; both the frontend and backend
need `frontend_i18n.message_flags` to read and write conversation history. Waiting
for only the user table would not gate upgrades where the older table already exists.
Polls with psql from the same image Postgres uses, so the client is guaranteed
present and already pulled. Runs after semanexus.waitForDeps, so Postgres is reachable.
*/}}
{{- define "semanexus.waitForSchema" -}}
- name: wait-for-schema
  image: "{{ .Values.postgres.image.repository }}:{{ .Values.postgres.image.tag }}"
  imagePullPolicy: {{ .Values.imagePullPolicy }}
  envFrom:
    - secretRef:
        name: {{ include "semanexus.secretName" . }}
  command:
    - sh
    - -c
    - |
      until PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" \
        -U "$POSTGRES_USER" -d "$POSTGRES_DATABASE" -tAc \
        "SELECT 1 WHERE EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema='frontend' AND table_name='user') AND EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='frontend_i18n' AND table_name='message_flags' AND column_name='is_error' AND data_type='boolean' AND is_nullable='NO') AND EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='frontend_i18n' AND table_name='message_flags' AND column_name='message_id' AND data_type='uuid' AND is_nullable='NO') AND EXISTS (SELECT 1 FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid JOIN pg_namespace n ON n.oid=t.relnamespace WHERE n.nspname='frontend_i18n' AND t.relname='message_flags' AND c.contype='p') AND EXISTS (SELECT 1 FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid JOIN pg_namespace n ON n.oid=t.relnamespace WHERE n.nspname='frontend_i18n' AND t.relname='message_flags' AND c.contype='f' AND c.confrelid=to_regclass('frontend.messages') AND c.confdeltype='c')" \
        2>/dev/null | grep -q 1; do
        echo "waiting for prisma schema (frontend.user and frontend_i18n.message_flags)..."
        sleep 2
      done
  {{- include "semanexus.initResources" . | nindent 2 }}
{{- end -}}

{{/*
Init container that blocks until the backend's Alembic migrations have been
applied *to the revision this release ships*. Without it the backend goes Ready
and serves 500s on every catalog call while semanexus-migrate is still running --
the Job is a normal release resource, so nothing else orders the two.

Gating on a table's existence is not enough: it is satisfied from the first
install onward, so on an upgrade that adds a column the new Pods roll out while
the migration is still running and every query touching that column fails with
UndefinedColumn. This compares `alembic_version.version_num` against the head
revision baked into the image at build time, so it blocks on upgrades too.

Mirrors semanexus.waitForSchema, which gates Prisma's schemas.
Runs after semanexus.waitForDeps, so Postgres is reachable.
*/}}
{{- define "semanexus.waitForCatalogSchema" -}}
- name: wait-for-catalog-schema
  image: "{{ .Values.postgres.image.repository }}:{{ .Values.postgres.image.tag }}"
  imagePullPolicy: {{ .Values.imagePullPolicy }}
  envFrom:
    - secretRef:
        name: {{ include "semanexus.secretName" . }}
  command:
    - sh
    - -c
    - |
      until PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" \
        -U "$POSTGRES_USER" -d "$POSTGRES_DATABASE" -tAc \
        "SELECT 1 FROM public.alembic_version WHERE version_num = '{{ .Values.backend.alembicRevision }}'" \
        2>/dev/null | grep -q 1; do
        echo "waiting for alembic revision {{ .Values.backend.alembicRevision }}..."
        sleep 2
      done
  {{- include "semanexus.initResources" . | nindent 2 }}
{{- end -}}

{{/*
Init container that blocks until the Prisma columns the backend writes to in the
`frontend` schema exist. The backend's chat persistence (server/chat/conversation_dal.py)
inserts into and updates Prisma-owned tables, and the frontend migrate Job runs in
parallel with the backend rollout. Gating on a table's existence is satisfied before
`prisma db push` adds a new column, so this checks information_schema.columns for
every column the backend's writes name that was added after the table itself.
Add a pair to `$columns` whenever such a write starts naming a new Prisma column.
Runs after semanexus.waitForDeps, so Postgres is reachable.
*/}}
{{- define "semanexus.waitForFrontendColumns" -}}
{{- $columns := list "messages.target_db" "conversation_analytics.target_db" -}}
{{- $pairs := list -}}
{{- range $columns -}}
{{- $parts := splitList "." . -}}
{{- $pairs = append $pairs (printf "('%s','%s')" (index $parts 0) (index $parts 1)) -}}
{{- end -}}
- name: wait-for-frontend-columns
  image: "{{ .Values.postgres.image.repository }}:{{ .Values.postgres.image.tag }}"
  imagePullPolicy: {{ .Values.imagePullPolicy }}
  envFrom:
    - secretRef:
        name: {{ include "semanexus.secretName" . }}
  command:
    - sh
    - -c
    - |
      until PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" \
        -U "$POSTGRES_USER" -d "$POSTGRES_DATABASE" -tAc \
        "SELECT count(*) FROM information_schema.columns WHERE table_schema='frontend' AND (table_name, column_name) IN ({{ join "," $pairs }})" \
        2>/dev/null | grep -qx {{ len $columns }}; do
        echo "waiting for prisma columns ({{ join ", " $columns }})..."
        sleep 2
      done
  {{- include "semanexus.initResources" . | nindent 2 }}
{{- end -}}

{{/*
Tiny resource bounds for the busybox wait-* init containers. Without an explicit
limit, some namespace LimitRanges inject a large default limits.cpu, which
(because pod quota counts max(initContainers, sum(containers))) can make every
pod claim that much CPU and exhaust a ResourceQuota.
*/}}
{{- define "semanexus.initResources" -}}
resources:
  requests:
    cpu: 10m
    memory: 16Mi
  limits:
    cpu: 100m
    memory: 64Mi
{{- end -}}
