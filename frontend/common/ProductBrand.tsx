// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : ProductBrand.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import Image from 'next/image';
import { PRODUCT_NAME } from '@/constants/brand';

export const ProductMark = ({ size = 24 }: { size?: number }) => (
	<Image src="/brand/semanexus-mark.svg" alt="" width={size} height={size} unoptimized />
);

export const ProductBrand = ({
	variant = 'compact',
}: {
	variant?: 'compact' | 'header' | 'lockup';
}) =>
	variant === 'lockup' ? (
		<div className="flex aspect-[3.25] w-full max-w-[22rem] items-center overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-700">
			<Image
				src="/brand/semanexus-logo.webp"
				alt={PRODUCT_NAME}
				width={1672}
				height={941}
				sizes="(max-width: 400px) calc(100vw - 3rem), 352px"
				className="h-auto w-full shrink-0"
			/>
		</div>
	) : (
		<div className="flex shrink-0 items-center gap-2">
			<ProductMark />
			<span
				className={`text-sm font-semibold whitespace-nowrap text-brand-deep dark:text-zinc-100${variant === 'header' ? ' sr-only sm:not-sr-only' : ''}`}
			>
				{PRODUCT_NAME}
			</span>
		</div>
	);
