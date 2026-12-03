// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : ExplorationLoader.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import Image from 'next/image';
import { useI18n } from '@/i18n';

type ExplorationLoaderProps = {
	overlay?: boolean;
};

export const ExplorationLoader = ({ overlay = false }: ExplorationLoaderProps) => {
	const { t } = useI18n();
	return (
		<div
			className={`flex h-full w-full flex-col items-center justify-center bg-zinc-50 dark:bg-zinc-950${
				overlay ? ' absolute inset-0 z-10' : ''
			}`}
			role="status"
			aria-label={t('Loading exploration')}
		>
			<Image
				src="/brand/semanexus-exploration.svg"
				alt=""
				width={280}
				height={180}
				unoptimized
				loading="eager"
				className="h-auto w-full max-w-[280px]"
			/>
			<p className="mt-1 px-4 text-center text-sm text-secondary dark:text-zinc-400">
				{t('Finding nodes. Stretching relationships. Will be ready in a snap…')}
			</p>
		</div>
	);
};
