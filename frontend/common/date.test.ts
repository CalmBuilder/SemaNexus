// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : date.test.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest';
import { formatDate, formatDateForLocale } from './date';

describe('date display', () => {
	it('uses a localized date without changing the represented day', () => {
		const value = '2026-12-01T13:45:00';
		expect(formatDateForLocale(value, 'zh-CN')).toBe('2026年12月01日');
		expect(formatDateForLocale(value, 'en')).toBe('Dec 01 2026');
	});

	it('preserves explicit formats used by downloads', () => {
		expect(formatDate('2026-12-01T13:45:00', 'YYYYMMDD-HHmm')).toBe('20261201-1345');
	});
});
