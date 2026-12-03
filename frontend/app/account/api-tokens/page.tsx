// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { Metadata } from 'next';
import { getServerLocale } from '@/i18n/server';
import { translate } from '@/i18n/translate';
import { redirect } from 'next/navigation';
import { requireUser } from '@/auth/auth-guards';
import { userCan } from '@/auth/permissions';
import { ApiTokensView } from '@/components/apiTokensPage/ApiTokensView';

export async function generateMetadata(): Promise<Metadata> {
	return { title: translate(await getServerLocale(), 'API Tokens') };
}

export default async function ApiTokensPage() {
	const session = await requireUser();
	const allowed = userCan(
		{ id: session.user.id, role: session.user.role ?? null },
		{ apiToken: ['manage'] },
	);
	if (!allowed) redirect('/chat');
	return <ApiTokensView />;
}
