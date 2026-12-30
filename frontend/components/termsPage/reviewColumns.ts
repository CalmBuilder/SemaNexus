// SPDX-License-Identifier: Apache-2.0
import { explorationApi } from '../../api/exploration';
import type { ColumnAttributeExplorationDetails } from '@/types/exploration';
import type { AttributeColumnRef, ColumnAttribute } from '@/types/terms';

// Use the raw catalog description. The data page may substitute attribute text.
export const loadReviewColumns = async (
	attr: Pick<ColumnAttribute, 'id' | 'primary_column' | 'referenced_columns'>,
	termId: string,
	signal: AbortSignal,
) => {
	const columns: ColumnAttributeExplorationDetails['columns'] = [];
	const ids = new Set<string>();
	let total: number | undefined;
	do {
		signal.throwIfAborted();
		const result = await explorationApi.getColumnAttributeExplorationDetails(attr.id, {
			skip: columns.length,
			limit: 100,
		});
		const page = result.data;
		if (
			result.error ||
			page?.term?.id !== termId ||
			!Number.isSafeInteger(page.columns_total) ||
			(total !== undefined && total !== page.columns_total) ||
			(!page.columns.length && page.columns_total !== columns.length)
		)
			throw new Error('Incomplete attribute links');
		total = page.columns_total;
		for (const col of page.columns) {
			if (
				!col.id ||
				ids.has(col.id) ||
				!col.name ||
				!col.database_name ||
				!col.schema_name ||
				!col.table_name ||
				!col.database_id ||
				!col.schema_id ||
				!col.table_id ||
				!col.relationship_types.length ||
				!col.relationship_types.every(
					(kind) => kind === 'HAS_ATTRIBUTE' || kind === 'SEMANTIC_FK',
				)
			)
				throw new Error('Invalid column binding');
			ids.add(col.id);
			columns.push(col);
		}
	} while (columns.length < total);
	const owner = attr.primary_column;
	const owners = columns.filter((c) => c.relationship_types.includes('HAS_ATTRIBUTE'));
	const refs = columns.filter((c) => c.relationship_types.includes('SEMANTIC_FK'));
	const matches = (col: (typeof columns)[number], ref: AttributeColumnRef) =>
		col.id === ref.id &&
		col.table_id === ref.table_id &&
		col.database_id === ref.db_id &&
		col.schema_id === ref.schema_id &&
		col.table_name === ref.table_name &&
		col.name === ref.column_name;
	if (
		columns.length !== total ||
		(owner ? !owners.some((c) => matches(c, owner)) : owners.length > 0) ||
		refs.length !== attr.referenced_columns.length ||
		!refs.every((c) => attr.referenced_columns.some((ref) => matches(c, ref)))
	)
		throw new Error('Attribute links changed');
	return columns;
};
