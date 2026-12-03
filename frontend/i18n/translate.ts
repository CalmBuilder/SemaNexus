// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : translate.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { chineseMessages } from './messages';
import type { Locale } from './locale';

export type TranslationParams = Record<string, string | number>;

export const translate = (locale: Locale, key: string, params?: TranslationParams): string => {
	const message =
		locale === 'zh-CN' && Object.prototype.hasOwnProperty.call(chineseMessages, key)
			? chineseMessages[key]
			: key;
	if (!params) return message;
	return message.replace(/\{([^{}]+)\}/g, (placeholder, name: string) =>
		Object.prototype.hasOwnProperty.call(params, name) ? String(params[name]) : placeholder,
	);
};
