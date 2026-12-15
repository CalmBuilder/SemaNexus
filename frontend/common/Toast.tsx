// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : Toast.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { useEffect, useRef, useSyncExternalStore } from 'react';
import Link from 'next/link';
import { createPortal } from 'react-dom';
import { Button } from '@/common/Button';
import { Spinner } from '@/common/Spinner';
import { Size, ButtonTheme } from '@/enums/button';
import { ToastVariant } from '@/enums/toast';
import { useI18n } from '@/i18n';

type ToastProps = {
	open: boolean;
	message: string;
	title?: string;
	variant?: ToastVariant;
	action?: { label: string; href: string };
	onClose: () => void;
};

// Show a coloured icon, message and close button in a viewport notification.

const iconColorClass: Record<ToastVariant, string> = {
	[ToastVariant.Error]: 'text-red-600 dark:text-red-400',
	[ToastVariant.Success]: 'text-emerald-600 dark:text-emerald-400',
	[ToastVariant.Info]: 'text-sky-600 dark:text-sky-400',
	[ToastVariant.Loading]: 'text-brand dark:text-brand-light',
};

const VariantIcon = ({ variant }: { variant: ToastVariant }) => {
	const className = `h-5 w-5 shrink-0 ${iconColorClass[variant]}`;
	const stroke = {
		viewBox: '0 0 24 24',
		fill: 'none',
		stroke: 'currentColor',
		strokeWidth: 2,
		strokeLinecap: 'round' as const,
		strokeLinejoin: 'round' as const,
		'aria-hidden': true,
		className,
	};

	if (variant === ToastVariant.Success) {
		return (
			<svg {...stroke}>
				<circle cx="12" cy="12" r="10" />
				<path d="M8 12l2.5 2.5L16 9" />
			</svg>
		);
	}
	if (variant === ToastVariant.Info) {
		return (
			<svg {...stroke}>
				<circle cx="12" cy="12" r="10" />
				<line x1="12" y1="16" x2="12" y2="12" />
				<line x1="12" y1="8" x2="12.01" y2="8" />
			</svg>
		);
	}
	if (variant === ToastVariant.Loading) {
		return <Spinner className={className} />;
	}
	return (
		<svg {...stroke}>
			<circle cx="12" cy="12" r="10" />
			<line x1="12" y1="8" x2="12" y2="12" />
			<line x1="12" y1="16" x2="12.01" y2="16" />
		</svg>
	);
};

const defaultTitle: Record<ToastVariant, string | undefined> = {
	[ToastVariant.Error]: 'Error',
	[ToastVariant.Success]: undefined,
	[ToastVariant.Info]: undefined,
	[ToastVariant.Loading]: undefined,
};

const capitalizeFirst = (value: string): string =>
	value.length === 0 ? value : value.charAt(0).toUpperCase() + value.slice(1);

// Track hydration via useSyncExternalStore so the snapshot differs between
// server (false) and client (true) without a setState-in-effect.
const subscribeHydration = () => () => {};
const getHydratedSnapshot = () => true;
const getHydratedServerSnapshot = () => false;

export const Toast = ({
	open,
	message,
	title,
	variant = ToastVariant.Error,
	action,
	onClose,
}: ToastProps) => {
	const { t } = useI18n();
	const mounted = useSyncExternalStore(
		subscribeHydration,
		getHydratedSnapshot,
		getHydratedServerSnapshot,
	);
	const onCloseRef = useRef(onClose);
	useEffect(() => {
		onCloseRef.current = onClose;
	}, [onClose]);
	const isLong = (title ?? '').length + message.length > 80;
	useEffect(() => {
		if (!open || variant === ToastVariant.Loading || variant === ToastVariant.Error || isLong)
			return;
		const timer = window.setTimeout(() => onCloseRef.current(), 4000);
		return () => window.clearTimeout(timer);
	}, [open, message, isLong, variant]);

	if (!mounted || !open) return null;

	const fallbackTitle = defaultTitle[variant];
	const resolvedTitle = title ?? (fallbackTitle ? t(fallbackTitle) : undefined);

	return createPortal(
		<div
			role="status"
			aria-live="polite"
			className="pointer-events-none fixed inset-x-0 bottom-[3%] z-[100] flex justify-center px-4"
		>
			<div className="pointer-events-auto flex max-w-md items-center gap-2 rounded-lg border border-zinc-200 bg-surface-default px-3 py-2 shadow-lg dark:border-zinc-700 dark:bg-zinc-800">
				<VariantIcon variant={variant} />
				{resolvedTitle ? (
					<span className="text-sm font-semibold text-heading">{resolvedTitle}</span>
				) : null}
				<span className="text-sm text-heading">{capitalizeFirst(message)}</span>
				{action && (
					<Link
						href={action.href}
						className="text-sm whitespace-nowrap text-brand underline dark:text-brand-light"
					>
						{t(action.label)}
					</Link>
				)}
				<Button
					theme={ButtonTheme.IconNeutral}
					size={Size.SMALL}
					iconOnly
					type="button"
					onClick={onClose}
					aria-label={t('Dismiss notification')}
				>
					<svg
						viewBox="0 0 24 24"
						fill="none"
						stroke="currentColor"
						strokeWidth={2}
						strokeLinecap="round"
						strokeLinejoin="round"
						className="h-4 w-4"
					>
						<line x1="18" y1="6" x2="6" y2="18" />
						<line x1="6" y1="6" x2="18" y2="18" />
					</svg>
				</Button>
			</div>
		</div>,
		document.body,
	);
};
