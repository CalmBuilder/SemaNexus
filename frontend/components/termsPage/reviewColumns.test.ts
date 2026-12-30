// SPDX-License-Identifier: Apache-2.0
import { beforeEach, expect, it, vi } from 'vitest';
import { explorationApi } from '../../api/exploration';
import { loadReviewColumns } from './reviewColumns';

vi.mock('../../api/exploration', () => ({
	explorationApi: { getColumnAttributeExplorationDetails: vi.fn() },
}));
const fetchPage = vi.mocked(explorationApi.getColumnAttributeExplorationDetails);
const owner = {
	id: 'c',
	table_id: 't',
	table_name: 'ledger',
	column_name: 'amount',
	db_id: 'd',
	schema_id: 's',
};
const ref = { ...owner, id: 'r', db_id: 'other' };
const attr = { id: 'a', primary_column: owner, referenced_columns: [ref] };
const direct = {
	id: 'c',
	name: 'amount',
	table_name: 'ledger',
	table_id: 't',
	schema_id: 's',
	schema_name: 'public',
	database_name: 'finance',
	database_id: 'd',
	data_type: 'numeric',
	description: null,
	description_certified: false,
	relationship_types: ['HAS_ATTRIBUTE'],
};
const linked = {
	...direct,
	id: 'r',
	database_id: 'other',
	database_name: 'orders',
	relationship_types: ['SEMANTIC_FK'],
};
const page = (columns: (typeof direct)[], total = 2, term = 'term') => ({
	data: { columns, columns_total: total, term: { id: term, name: null, description: null } },
});
const load = () => loadReviewColumns(attr, 'term', new AbortController().signal);
beforeEach(() => {
	fetchPage.mockReset();
});
it('keeps same-named columns distinct and reads every page', async () => {
	fetchPage.mockResolvedValueOnce(page([direct])).mockResolvedValueOnce(page([linked]));
	await expect(load()).resolves.toEqual([direct, linked]);
	expect(fetchPage).toHaveBeenLastCalledWith('a', { skip: 1, limit: 100 });
});
it.each([
	['duplicate', page([direct])],
	['missing', page([])],
	['recount', page([linked], 3)],
	['wrong term', page([linked], 2, 'other')],
	['unknown link', page([{ ...linked, relationship_types: ['OTHER'] }])],
	['rebound', page([{ ...linked, database_id: 'd' }])],
	['renamed', page([{ ...linked, name: 'changed' }])],
] as const)('rejects partial results on %s', async (_, bad) => {
	fetchPage.mockResolvedValueOnce(page([direct])).mockResolvedValueOnce(bad);
	await expect(load()).rejects.toThrow();
});
it('distinguishes a detached attribute from a missing page', async () => {
	fetchPage.mockResolvedValue(page([], 0));
	await expect(load()).rejects.toThrow();
	await expect(
		loadReviewColumns(
			{ id: 'a', primary_column: null, referenced_columns: [] },
			'term',
			new AbortController().signal,
		),
	).resolves.toEqual([]);
});
