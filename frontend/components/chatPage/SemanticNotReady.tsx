// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : SemanticNotReady.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { EmptyState } from '@/common/EmptyState';
import { ProductMark } from '@/common/ProductBrand';
import { EmptyStateVariant } from '@/enums/emptyState';
import { useI18n } from '@/i18n';

// Blocks the chat conversation area when the semantic layer hasn't been
// calculated yet: the agent can't answer questions without it.
export const SemanticNotReady = () => {
	const { t } = useI18n();
	return (
		<EmptyState
			variant={EmptyStateVariant.Welcome}
			illustration={
				<div className="flex h-12 w-12 items-center justify-center rounded-xl bg-brand/15 dark:bg-zinc-100">
					<ProductMark size={30} />
				</div>
			}
			title={t('Semantic Layer Not Ready')}
			description={t(
				"The semantic layer hasn't been created yet, so I can't answer questions.",
			)}
		/>
	);
};
