// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : SettingsPanelLayout.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { type ReactNode } from 'react';
import { useI18n } from '@/i18n';
import { BackPanelLayout } from '@/common/BackPanelLayout';
import { SettingsNav } from '@/components/settings/SettingsNav';

type SettingsPanelLayoutProps = {
	children: ReactNode;
};

export const SettingsPanelLayout = ({ children }: SettingsPanelLayoutProps) => {
	const { t } = useI18n();
	return (
		<BackPanelLayout
			panelAriaLabel={t('Settings sections')}
			expandAriaLabel={t('Expand settings menu')}
			collapseAriaLabel={t('Collapse settings menu')}
			panel={<SettingsNav />}
			collapsedPanel={<SettingsNav collapsed />}
		>
			{children}
		</BackPanelLayout>
	);
};
