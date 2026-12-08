// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : layout.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { Metadata } from 'next';
import { getServerLocale } from '@/i18n/server';
import { translate } from '@/i18n/translate';
import { SettingsPanelLayout } from '@/components/settings/SettingsPanelLayout';
import { requireAdmin } from '@/auth/auth-guards';

export async function generateMetadata(): Promise<Metadata> {
	return { title: translate(await getServerLocale(), 'Settings') };
}

// The entire Settings section (Connections, Zones, Users, SSO) is admin-only.
// This is the real gate; the nav rail also hides Settings from non-admins.
export default async function SettingsLayout({ children }: { children: React.ReactNode }) {
	await requireAdmin();

	return <SettingsPanelLayout>{children}</SettingsPanelLayout>;
}
