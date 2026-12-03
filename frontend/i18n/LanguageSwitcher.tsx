// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : LanguageSwitcher.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { useI18n } from './index';
import { LOCALE_COOKIE, type Locale } from './locale';

export const LanguageSwitcher = () => {
	const { locale, t } = useI18n();

	const changeLanguage = (next: Locale) => {
		if (next === locale) return;
		document.cookie = `${LOCALE_COOKIE}=${next}; Path=/; Max-Age=31536000; SameSite=Lax`;
		window.location.reload();
	};

	return (
		<label className="flex shrink-0 items-center gap-1 text-sm text-body dark:text-zinc-300">
			<span className="sr-only">{t('Language')}</span>
			<select
				aria-label={t('Language')}
				value={locale}
				onChange={(event) => changeLanguage(event.target.value as Locale)}
				className="cursor-pointer rounded-md border border-zinc-300 bg-white px-2 py-1 text-sm text-body dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-200"
			>
				<option value="zh-CN">中文</option>
				<option value="en">English</option>
			</select>
		</label>
	);
};
