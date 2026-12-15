// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it, vi } from 'vitest';
import { applyBulkCertification } from './bulkCertification';

describe('bulk certification', () => {
	it('skips unchanged and duplicate rows and reports both returned and thrown failures', async () => {
		const update = vi.fn(async (id: string) => {
			if (id === 'denied') return false;
			if (id === 'offline') throw new Error('offline');
			return true;
		});
		const result = await applyBulkCertification(
			[
				{ id: 'done', certified: true },
				{ id: 'ok', certified: false },
				{ id: 'ok', certified: false },
				{ id: 'denied', certified: false },
				{ id: 'offline', certified: false },
			],
			true,
			update,
		);
		expect(result).toEqual({ updated: 1, failed: 2 });
		expect(update.mock.calls.map(([id]) => id)).toEqual(['ok', 'denied', 'offline']);
	});
});
