// SPDX-License-Identifier: Apache-2.0

import { beforeEach, describe, expect, it, vi } from 'vitest';

const getTablesForSchema = vi.hoisted(() => vi.fn());
vi.mock('@/api/datasources', () => ({ datasources: { getTablesForSchema } }));
import { loadTableTags } from './loadTableTags';

describe('loadTableTags', () => {
	beforeEach(() => getTablesForSchema.mockReset());
	it('reads real tags including an empty tag list', async () => {
		getTablesForSchema.mockResolvedValue({
			data: [
				{ id: 'one', tags: [{ id: 'a' }] },
				{ id: 'two', tags: [] },
			],
		});
		await expect(
			loadTableTags([
				{ id: 'one', schemaId: 's' },
				{ id: 'two', schemaId: 's' },
			]),
		).resolves.toEqual([
			{ id: 'one', tags: ['a'] },
			{ id: 'two', tags: [] },
		]);
	});
	it('fails rather than treating missing metadata as an empty tag list', async () => {
		getTablesForSchema.mockResolvedValueOnce({ error: true });
		await expect(loadTableTags([{ id: 'one', schemaId: 's' }])).rejects.toThrow();
		getTablesForSchema.mockResolvedValueOnce({ data: [{ id: 'one' }] });
		await expect(loadTableTags([{ id: 'one', schemaId: 's' }])).rejects.toThrow();
		await expect(loadTableTags([{ id: 'one' }])).rejects.toThrow();
	});
});
