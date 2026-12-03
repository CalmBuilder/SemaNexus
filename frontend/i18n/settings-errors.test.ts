// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : settings-errors.test.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest';
import { translateSettingsError } from './settings-errors';
import { translate } from './translate';

const chinese = (key: string, params?: Record<string, string | number>) =>
	translate('zh-CN', key, params);
const english = (key: string, params?: Record<string, string | number>) =>
	translate('en', key, params);

describe('settings API errors', () => {
	it('translates fixed and parameterized errors without losing details', () => {
		expect(translateSettingsError('Invalid issuer URL.', chinese)).toBe('签发方 URL 无效。');
		expect(translateSettingsError('Discovery request failed (HTTP 503).', chinese)).toBe(
			'发现请求失败（HTTP 503）。',
		);
		expect(translateSettingsError("Tag with name '财务' already exists", chinese)).toBe(
			"已存在名为 '财务' 的标签。",
		);
		expect(translateSettingsError('Unknown user id(s): a, b', chinese)).toBe(
			'未知用户 ID：a, b。',
		);
	});

	it('preserves English messages and unknown errors', () => {
		const known = 'Discovery request failed (HTTP 503).';
		const unknown = 'Vendor error with details: 27';
		expect(translateSettingsError(known, english)).toBe(known);
		expect(translateSettingsError(unknown, chinese)).toBe(unknown);
	});
});
