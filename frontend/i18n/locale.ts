// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : locale.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

export type Locale = 'zh-CN' | 'en';

export const DEFAULT_LOCALE: Locale = 'zh-CN';
export const LOCALE_COOKIE = 'semanexus_locale';

export const resolveLocale = (value: string | undefined): Locale =>
	value === 'en' ? 'en' : DEFAULT_LOCALE;
