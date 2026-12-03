<!--
@Time    : 2026/12/02 12:17
@Author  : zhanglp8181
@File    : CONTAINER_THIRD_PARTY_NOTICES.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# Container Third-Party Notices

This file covers what the SemaNexus container images add on top of their
base image. The application's own open-source dependencies (Python and npm
packages) are listed separately in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

Every image ships these files under `/licenses/`: `LICENSE`,
`THIRD_PARTY_NOTICES.md`, and this file.

## Source code

The source for third-party components is available from the project URLs and
license references below and in `THIRD_PARTY_NOTICES.md`. Ubuntu source packages
are available from https://packages.ubuntu.com/. Dependency attribution is
retained in `THIRD_PARTY_NOTICES.md`.

## Base image

All three images use the official Ubuntu 22.04 base image (`ubuntu:22.04`):

| Image | Base |
| --- | --- |
| `semanexus/server` (backend and ingestion) | `ubuntu:22.04` |
| `semanexus/web` | `ubuntu:22.04` |
| `semanexus/mcp` | `ubuntu:22.04` |

## Components added on top of the base image

### `semanexus/server` (backend and ingestion) — `Dockerfile`

| Component | Version | License | Project URL |
| --- | --- | --- | --- |
| CPython (python-build-standalone, installed by uv) | 3.12 | PSF-2.0, plus the licenses of its bundled libraries | https://github.com/astral-sh/python-build-standalone |
| Python packages in `/opt/venv` | per `uv.lock` | see `THIRD_PARTY_NOTICES.md` (Backend) | — |
| `ca-certificates` (Ubuntu package) | jammy | MPL-2.0 (certificate data), GPL-2.0-or-later (scripts) | https://packages.ubuntu.com/jammy/ca-certificates |
| `libpq5` (Ubuntu package) | jammy | PostgreSQL License | https://www.postgresql.org |
| `tini` (Ubuntu package) | jammy | MIT | https://github.com/krallin/tini |

### `semanexus/web` — `frontend/Dockerfile`

| Component | Version | License | Project URL |
| --- | --- | --- | --- |
| Node.js, including its bundled npm and Corepack (NodeSource package) | 22.x | MIT, plus the licenses of its bundled dependencies | https://github.com/nodejs/node |
| npm packages in the Next.js standalone bundle | per `frontend/pnpm-lock.yaml` | see `THIRD_PARTY_NOTICES.md` (Frontend runtime) | — |
| Prisma CLI and engines (`/app/migrate`) | 7.7.0 | Apache-2.0 | https://github.com/prisma/prisma |
| dotenv (`/app/migrate`) | 17.4.2 | BSD-2-Clause | https://github.com/motdotla/dotenv |
| Geist and Geist Mono fonts (bundled by `next/font`) | — | SIL Open Font License 1.1 | https://github.com/vercel/geist-font |
| `ca-certificates` (Ubuntu package) | jammy | MPL-2.0 (certificate data), GPL-2.0-or-later (scripts) | https://packages.ubuntu.com/jammy/ca-certificates |
| `tini` (Ubuntu package) | jammy | MIT | https://github.com/krallin/tini |

### `semanexus/mcp` — `mcp/Dockerfile`

| Component | Version | License | Project URL |
| --- | --- | --- | --- |
| CPython (python-build-standalone, installed by uv) | 3.12 | PSF-2.0, plus the licenses of its bundled libraries | https://github.com/astral-sh/python-build-standalone |
| Python packages in `/opt/venv` | per `mcp/uv.lock` | see `THIRD_PARTY_NOTICES.md` (MCP server) | — |
| `ca-certificates` (Ubuntu package) | jammy | MPL-2.0 (certificate data), GPL-2.0-or-later (scripts) | https://packages.ubuntu.com/jammy/ca-certificates |
| `tini` (Ubuntu package) | jammy | MIT | https://github.com/krallin/tini |

Build-only tools (uv, compilers, `curl`, `gnupg`, pnpm) are used in earlier
build stages and are not present in the final images. The frontend runtime
removes npm and Corepack after preparing the migration tools.

## Updating this file

Update this file whenever a Dockerfile changes its base image, its apt
packages, or the runtimes it installs. `THIRD_PARTY_NOTICES.md` tracks
dependency changes.
