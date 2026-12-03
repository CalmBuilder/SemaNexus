// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : prisma.config.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { config } from 'dotenv';
import { defineConfig } from 'prisma/config';

config({ path: '../.env' });

const user = process.env.POSTGRES_USER ?? 'postgres';
const password = process.env.POSTGRES_PASSWORD ?? '';
const host = process.env.POSTGRES_HOST ?? 'localhost';
const port = process.env.POSTGRES_PORT ?? '5432';
const database = process.env.POSTGRES_DATABASE ?? 'semanexus';

export default defineConfig({
	schema: 'prisma/schema.prisma',
	migrations: {
		path: 'prisma/migrations',
	},
	datasource: {
		// `?schema=frontend` is load-bearing. Prisma issues unqualified DDL and
		// lets the connection's search_path decide where it lands; without this
		// the tables follow the server default, which resolves `"$user"` to the
		// `same-name` schema because the role is also called `same-name`.
		// The URL chooses the default search path; schema.prisma separately lists
		// both Prisma-owned schemas, `frontend` and `frontend_i18n`.
		// Credentials are percent-encoded so a password with `@`, `:`, `/` or a
		// space doesn't split the URL.
		url: `postgresql://${encodeURIComponent(user)}:${encodeURIComponent(password)}@${host}:${port}/${database}?schema=frontend`,
	},
});
