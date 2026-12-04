// SPDX-License-Identifier: Apache-2.0

import { connectionsApi } from '@/api/connections';
import { requireAdmin } from '@/auth/auth-guards';
import { SQL_QUERY_TIMEOUT_SECONDS_KEY, getAllFlags } from '@/lib/configurations';
import { getPrisma } from '@/lib/prisma';
import { readConnectionsEnvSource } from '@/lib/server/connections';
import {
	readSemanticContentLanguage,
	SEMANTIC_CONTENT_LANGUAGE_KEY,
} from '@/lib/semanticContentLanguage';
import { readSqlQueryTimeout } from '@/lib/sqlQueryTimeout';
import { ManagementForm } from './ManagementForm';

const ManagementPage = async () => {
	await requireAdmin();
	// Fetch on the server so every control renders in the correct state on first
	// paint, with no client-side flash.
	const [flags, timeoutRow, connections, isEnvSource, languageRow] = await Promise.all([
		getAllFlags(),
		getPrisma().configuration.findUnique({ where: { key: SQL_QUERY_TIMEOUT_SECONDS_KEY } }),
		connectionsApi.getAll(),
		readConnectionsEnvSource(),
		getPrisma().configuration.findUnique({ where: { key: SEMANTIC_CONTENT_LANGUAGE_KEY } }),
	]);
	// `connections.count` only reflects UI-managed connections (stored on the
	// catalog database row / Vault) — it's always 0 when connections instead
	// come from CONNECTION_STRINGS, since that path never writes either. Treat
	// env-managed mode as "databases connected" too, otherwise this would tell
	// an operator to "connect a data source" they already configured.
	const hasDatabases = (!connections.error && connections.count > 0) || isEnvSource === true;
	return (
		<ManagementForm
			initialFlags={flags}
			initialTimeoutSeconds={readSqlQueryTimeout(timeoutRow?.value)}
			initialLanguage={readSemanticContentLanguage(languageRow?.value)}
			hasDatabases={hasDatabases}
		/>
	);
};

export default ManagementPage;
