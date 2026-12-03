// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : ViewToggle.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { Button } from '@/common/Button';
import { Size, ButtonTheme } from '@/enums/button';
import { Icon, IconName } from '@/common/icons';
import { ExplorationLayer } from '@/enums/exploration';
import { useI18n } from '@/i18n';

type ViewToggleProps = {
	layer: ExplorationLayer;
	onToggle: () => void;
};

export const ViewToggle = ({ layer, onToggle }: ViewToggleProps) => {
	const { t } = useI18n();
	const isSemantic = layer === ExplorationLayer.Semantic;

	return (
		<Button
			theme={ButtonTheme.Primary}
			size={Size.LARGE}
			type="button"
			onClick={onToggle}
			iconPosition="left"
			shadow
		>
			<Icon name={isSemantic ? IconName.Database : IconName.Terms} className="h-4 w-4" />
			{t(isSemantic ? 'Switch to Data Objects' : 'Switch to Semantic Objects')}
		</Button>
	);
};
