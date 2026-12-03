// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : translate.test.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest';
import { resolveLocale } from './locale';
import { translate } from './translate';

describe('locale selection', () => {
	it('defaults to Simplified Chinese when there is no supported preference', () => {
		expect(resolveLocale(undefined)).toBe('zh-CN');
		expect(resolveLocale('unknown')).toBe('zh-CN');
		expect(resolveLocale('zh-CN')).toBe('zh-CN');
		expect(resolveLocale('en')).toBe('en');
	});
});

describe('translation', () => {
	it('uses the requested language without sharing locale state', () => {
		expect(translate('zh-CN', 'User menu')).toBe('用户菜单');
		expect(translate('en', 'User menu')).toBe('User menu');
		expect(translate('zh-CN', 'User menu')).toBe('用户菜单');
	});

	it('localizes the exploration loading message', () => {
		const message = 'Finding nodes. Stretching relationships. Will be ready in a snap…';
		expect(translate('zh-CN', message)).toBe('正在查找节点、梳理关联关系，很快就好…');
		expect(translate('en', message)).toBe(message);
	});

	it('keeps an unknown message readable and interpolates placeholders safely', () => {
		expect(translate('zh-CN', 'toString')).toBe('toString');
		expect(translate('zh-CN', 'Unknown {name} {name} {missing}', { name: '$&' })).toBe(
			'Unknown $& $& {missing}',
		);
		expect(translate('zh-CN', 'Version {version}', { version: '1.2' })).toBe('版本 1.2');
	});
});
