// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : apiSelects.test.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest';
import { serializeMessage } from './apiSelects';

describe('serializeMessage', () => {
	it('exposes true, false and unknown without changing the message', () => {
		const message = {
			id: 'one',
			content: 'Agent failed: this is a normal answer',
			sql_code: null,
			target_db: '合成业务库',
		};
		for (const value of [true, false, null] as const) {
			const flag = value === null ? null : { is_error: value };
			expect(serializeMessage({ ...message, flag })).toEqual({ ...message, is_error: value });
		}
	});
});
