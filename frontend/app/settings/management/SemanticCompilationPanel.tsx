// SPDX-License-Identifier: Apache-2.0

'use client';

import { type ReactNode, useEffect, useState } from 'react';
import { semanticCompilationApi } from '@/api/settings';
import { formatDate } from '@/common/date';
import { Icon, IconName } from '@/common/icons';
import { ConfirmModal } from '@/common/modal';
import { Spinner } from '@/common/Spinner';
import { useI18n } from '@/i18n';

/**
 * What goes with the `semantic_compilation_enabled` toggle: whether a run is
 * going, when the last one finished or failed, and the Reset action. The toggle
 * itself is an ordinary flag owned by the Management form, passed in as
 * `children` and rendered between the status and Reset.
 */
export const SemanticCompilationPanel = ({
	enabled,
	statusNonce,
	hasDatabases,
	onMessage,
	onError,
	children,
}: {
	enabled: boolean;
	/** Incremented after an enable save completes, which is when status is current. */
	statusNonce: number;
	hasDatabases: boolean;
	onMessage: (message: string) => void;
	onError: (message: string) => void;
	children: ReactNode;
}) => {
	const { t, locale } = useI18n();
	const [confirmModalOpen, setConfirmModalOpen] = useState(false);
	const [running, setRunning] = useState(false);
	const [lastSuccessAt, setLastSuccessAt] = useState<string | null>(null);
	const [placeholders, setPlaceholders] = useState(0);
	const [lastFailureAt, setLastFailureAt] = useState<string | null>(null);

	// Fetched on mount, then again after an enable save returns. The form bumps
	// `statusNonce` only then: the toggle itself flips earlier, and a fetch at
	// that moment would run before the compilation trigger exists.
	useEffect(() => {
		let current = true;
		semanticCompilationApi
			.getStatus()
			.then((result) => {
				if (!current) return;
				setRunning(result.running);
				setLastSuccessAt(result.last_success_at);
				setLastFailureAt(result.last_failure_at);
				setPlaceholders(result.placeholder_count ?? 0);
			})
			.catch(() => {});
		return () => {
			current = false;
		};
	}, [statusNonce]);

	// Only set when it's more recent than the last success (see history.py),
	// so a stale failure never outlives the run that fixed it.
	const failed = !running && lastFailureAt !== null;
	// A newly enabled instance that hasn't finished its first pass has no
	// history; showing "ready" with a "—" placeholder would be misleading.
	const hasHistory =
		placeholders > 0 || running || lastSuccessAt !== null || lastFailureAt !== null;

	const handleReset = () => {
		setConfirmModalOpen(false);
		// The ingestion service deletes in the background and answers 202, so the
		// request only starts the reset. Nothing here depends on the response, so
		// it is left unawaited and only a failure to reach the API is surfaced.
		onMessage(t('Semantic layer reset started — it runs in the background.'));
		semanticCompilationApi.reset().catch(() => {
			onError(t('Failed to reset the semantic layer. Please try again.'));
		});
	};

	if (!hasDatabases) {
		return (
			<div className="flex items-center rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-700">
				<span className="text-sm font-medium text-heading dark:text-zinc-100">
					{t('Please connect any data source')}
				</span>
			</div>
		);
	}

	return (
		<div className="flex flex-col gap-3">
			{enabled && hasHistory && (
				<div className="flex items-center justify-between rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-700">
					<div className="flex flex-col">
						<span className="text-sm font-medium text-heading dark:text-zinc-100">
							{running && t('Semantic compilation is running')}
							{!running && failed && t('Semantic compilation failed')}
							{!running &&
								!failed &&
								(placeholders
									? t(
											'Semantic compilation partially complete. Terms with failed generation: {count}.',
											{ count: placeholders },
										)
									: t('Semantic compilation is ready'))}
						</span>
						<span className="text-xs text-secondary">
							{failed && !running
								? t('Last attempt: {time}', {
										time: formatDate(
											lastFailureAt as string,
											locale === 'zh-CN'
												? 'YYYY年MM月DD日 HH:mm Z'
												: 'MMM DD YYYY, HH:mm Z',
										),
									})
								: t('Last semantic compilation: {time}', {
										time: lastSuccessAt
											? formatDate(
													lastSuccessAt,
													locale === 'zh-CN'
														? 'YYYY年MM月DD日 HH:mm Z'
														: 'MMM DD YYYY, HH:mm Z',
												)
											: '—',
									})}
						</span>
					</div>
					{running ? (
						<span title={t('Semantic Compilation Is Running')}>
							<Spinner className="h-4 w-4 shrink-0 text-[#205ca8]" />
						</span>
					) : !failed && placeholders > 0 ? (
						<span className="text-amber-600">
							<Icon name={IconName.Info} className="h-4 w-4" />
						</span>
					) : failed ? (
						<span
							className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-red-500/15 text-red-600 dark:text-red-400"
							title={t('Semantic Compilation Failed')}
						>
							<Icon name={IconName.Close} className="h-3 w-3" />
						</span>
					) : (
						<span
							className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[#205ca8]/15 text-[#205ca8]"
							title={t('Semantic Compilation Is Ready')}
						>
							<Icon name={IconName.Check} className="h-3 w-3" />
						</span>
					)}
				</div>
			)}

			{children}

			{enabled && (
				<div className="flex items-center justify-between rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-700">
					<div className="flex flex-col pr-4">
						<span className="text-sm font-medium text-heading dark:text-zinc-100">
							{t('Reset Semantic Layer')}
						</span>
						<span className="text-xs text-secondary">
							{t(
								'Deletes the semantic layer for every database, and rebuild it from scratch.',
							)}
						</span>
					</div>
					<button
						type="button"
						onClick={() => setConfirmModalOpen(true)}
						className="cursor-pointer rounded-lg border border-red-300 px-3 py-1.5 text-sm font-medium text-red-700 transition-colors hover:bg-red-50 dark:border-red-900/60 dark:text-red-300 dark:hover:bg-red-950/40"
					>
						{t('Reset')}
					</button>
				</div>
			)}

			<ConfirmModal
				open={confirmModalOpen}
				title={t('Reset Semantic Layer')}
				message={t('This deletes the semantic layer and a rebuild will be triggered.')}
				confirmLabel={t('Reset')}
				onConfirm={handleReset}
				onCancel={() => setConfirmModalOpen(false)}
			/>
		</div>
	);
};
