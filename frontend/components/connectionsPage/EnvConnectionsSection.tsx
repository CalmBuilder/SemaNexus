'use client';
// SPDX-License-Identifier: Apache-2.0

import { Icon, IconName } from '@/common/icons';
import { useI18n } from '@/i18n';

export type EnvConnectionsSectionProps = {
	/** Reduced to `scheme://user:***` by the backend — never a raw credential. */
	connectionStrings: string[];
	error?: string | null;
};

export const EnvConnectionsSection = ({
	connectionStrings,
	error = null,
}: EnvConnectionsSectionProps) => {
	const { t } = useI18n();
	return (
		<section className="flex w-full flex-col gap-3" aria-labelledby="env-connections-title">
			<div className="flex flex-col gap-1">
				<h2 id="env-connections-title" className="text-base font-semibold text-heading">
					{t('Connection Strings')}
				</h2>
				<p className="text-sm text-secondary">
					{t(
						'Set by CONNECTION_STRINGS. View only; change it in the deployment configuration. Only the connection type and user are shown.',
					)}
				</p>
			</div>
			<div
				role="note"
				className="flex items-start gap-2 rounded-lg border border-warning-bg bg-warning-bg px-4 py-3 text-sm text-body dark:text-warning"
			>
				<Icon name={IconName.Info} className="h-5 w-5 shrink-0" />
				<p>
					{t(
						'To add, change or remove a connection, update CONNECTION_STRINGS in the deployment configuration. Remove that variable to manage connections from this page.',
					)}
				</p>
			</div>
			{error ? (
				<p className="text-sm text-error-text">{error}</p>
			) : connectionStrings.length === 0 ? (
				<p className="text-sm text-secondary">
					{t('No connection strings are configured.')}
				</p>
			) : (
				<ul className="flex w-full flex-col gap-3">
					{connectionStrings.map((connectionString, index) => (
						<li
							key={`${index}:${connectionString}`}
							className="flex items-start gap-2 rounded-lg border border-zinc-200/90 bg-surface-default px-4 py-4 shadow-sm dark:border-zinc-700/90 dark:bg-zinc-950"
						>
							<Icon name={IconName.Database} className="h-6 w-6 shrink-0 text-body" />
							<code className="min-w-0 flex-1 font-mono text-sm break-all text-heading select-all">
								{connectionString}
							</code>
						</li>
					))}
				</ul>
			)}
		</section>
	);
};
