// SPDX-License-Identifier: Apache-2.0

import { datasources } from '@/api/datasources';

export type MissingTable = { id: string; schemaId?: string; databaseName?: string };

export const loadTableTags = async (missing: MissingTable[]) =>
	Promise.all(
		missing.map(async (entity) => {
			if (!entity.schemaId) throw new Error('Missing schema');
			const response = await datasources.getTablesForSchema(entity.schemaId, {
				databaseName: entity.databaseName,
			});
			const table = response.data?.find((item) => item.id === entity.id);
			if (response.error || !table || !Array.isArray(table.tags)) {
				throw new Error('Missing table tags');
			}
			return { id: entity.id, tags: table.tags.map((tag) => tag.id) };
		}),
	);
