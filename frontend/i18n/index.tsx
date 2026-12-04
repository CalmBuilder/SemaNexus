// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : index.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { createContext, useContext, useMemo } from 'react';
import type { ReactNode } from 'react';
import type { Locale } from './locale';
import { translate, type TranslationParams } from './translate';

type I18nContextValue = {
	locale: Locale;
	t: (key: string, params?: TranslationParams) => string;
};

const I18nContext = createContext<I18nContextValue | null>(null);

export const I18nProvider = ({ locale, children }: { locale: Locale; children: ReactNode }) => {
	const value = useMemo(
		() => ({
			locale,
			t: (key: string, params?: TranslationParams) => translate(locale, key, params),
		}),
		[locale],
	);
	return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
};

export const useI18n = (): I18nContextValue => {
	const context = useContext(I18nContext);
	if (!context) throw new Error('useI18n requires an I18nProvider');
	return context;
};

/** Translate a short static label in a client-rendered view. */
export const Translated = ({ text }: { text: string }) => {
	const { t } = useI18n();
	return t(text);
};
