// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : layout.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { Metadata } from 'next';
import { getServerLocale } from '@/i18n/server';
import { translate } from '@/i18n/translate';

export async function generateMetadata(): Promise<Metadata> {
	return { title: translate(await getServerLocale(), 'Analytics') };
}

export default function AnalyticsLayout({ children }: { children: React.ReactNode }) {
	return children;
}
