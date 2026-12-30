// SPDX-License-Identifier: Apache-2.0

'use client';

import { Fragment, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Tooltip } from '@/common/Tooltip';
import { featureFlagsApi, semanticContentLanguageApi } from '@/api/settings';
import { Icon, IconName } from '@/common/icons';
import { Toast } from '@/common/Toast';
import { Toggle } from '@/common/Toggle';
import { ToastVariant } from '@/enums/toast';
import { FEATURE_FLAG_DETAILS, type FeatureFlagKey } from '@/lib/featureFlags';
import { readSemanticContentLanguage } from '@/lib/semanticContentLanguage';
import type { SemanticContentLanguage } from '@/types/semanticContentLanguage';
import { useI18n } from '@/i18n';
import { SemanticCompilationPanel } from './SemanticCompilationPanel';
import { SemanticLocalizationPanel } from './SemanticLocalizationPanel';
import { SlackPanel } from './SlackPanel';
import { SqlQueryTimeoutCard } from './SqlQueryTimeoutCard';

const PAGE_HINT =
	"Turn features on or off for the whole instance. A change is saved immediately and overrides the deployment's environment and defaults.";

const SEMANTIC_COMPILATION_KEY = 'semantic_compilation_enabled' satisfies FeatureFlagKey;
const SLACK_KEY = 'slack_conversation_enabled' satisfies FeatureFlagKey;
const CONVERSATION_KEY = 'conversation_enabled' satisfies FeatureFlagKey;

// Do nothing while Conversation Memory is off: the backend skips them too.
const NEEDS_CONVERSATION: FeatureFlagKey[] = [
	'app_conversation_enabled',
	SLACK_KEY,
	'conversation_briefing_enabled',
];
const NEEDS_CONVERSATION_NOTE = 'Turn on Conversation Memory to use this.';

// Shown in the Agent section with the SQL timeout instead of their registry group.
const AGENT_FLAGS: FeatureFlagKey[] = ['visualization_enabled', 'kumo_prediction_enabled'];

// Groups in the order their first flag appears in the registry. Semantic
// Compilation and the agent flags are left out: they get their own sections.
const FLAG_GROUPS = (Object.keys(FEATURE_FLAG_DETAILS) as FeatureFlagKey[])
	.filter((key) => key !== SEMANTIC_COMPILATION_KEY && !AGENT_FLAGS.includes(key))
	.reduce<{ name: string; keys: FeatureFlagKey[] }[]>((groups, key) => {
		const { group } = FEATURE_FLAG_DETAILS[key];
		const existing = groups.find((entry) => entry.name === group);
		if (existing) existing.keys.push(key);
		else groups.push({ name: group, keys: [key] });
		return groups;
	}, []);

// Rendered above the Semantic Compilation section; every other group follows it.
const CATALOG_INGEST_GROUP = 'Catalog Ingest';
const GROUPS_BEFORE_COMPILATION = FLAG_GROUPS.filter(
	(group) => group.name === CATALOG_INGEST_GROUP,
);
const GROUPS_AFTER_COMPILATION = FLAG_GROUPS.filter((group) => group.name !== CATALOG_INGEST_GROUP);

export const ManagementForm = ({
	initialFlags,
	initialTimeoutSeconds,
	initialLanguage,
	hasDatabases,
}: {
	initialFlags: Record<FeatureFlagKey, boolean>;
	initialTimeoutSeconds: number;
	initialLanguage: SemanticContentLanguage;
	hasDatabases: boolean;
}) => {
	const { t } = useI18n();
	// Seeded from the server (see page.tsx) so the correct state renders on first
	// paint; updated optimistically and rolled back if the save fails.
	const router = useRouter();
	const [flags, setFlags] = useState(initialFlags);
	const [language, setLanguage] = useState(initialLanguage);
	const [savingLanguage, setSavingLanguage] = useState(false);
	const [saving, setSaving] = useState<Set<FeatureFlagKey>>(() => new Set());
	const [error, setError] = useState<string | null>(null);
	const [message, setMessage] = useState<string | null>(null);
	// Bumped only after an enable save returns, so the status panel refetches
	// once the compilation trigger has been accepted. Watching `enabled` would
	// fetch on the optimistic flip, before that trigger exists.
	const [compilationStatusNonce, setCompilationStatusNonce] = useState(0);

	const showMessage = (text: string) => {
		setError(null);
		setMessage(text);
	};
	const showError = (text: string) => {
		setMessage(null);
		setError(text);
	};

	const updateLanguage = async (next: SemanticContentLanguage) => {
		setSavingLanguage(true);
		setLanguage(next);
		try {
			const result = await semanticContentLanguageApi.set(next);
			if (result.error) throw new Error();
			setLanguage(result.language);
			showMessage(t('Language saved for the next compilation.'));
		} catch {
			setLanguage(language);
			showError(t('Failed to update setting. Please try again.'));
		} finally {
			setSavingLanguage(false);
		}
	};

	const setSavingKey = (key: FeatureFlagKey, isSaving: boolean) =>
		setSaving((current) => {
			const next = new Set(current);
			if (isSaving) next.add(key);
			else next.delete(key);
			return next;
		});

	const handleToggle = async (key: FeatureFlagKey) => {
		if (saving.has(key)) return;
		const next = !flags[key];
		const { name } = FEATURE_FLAG_DETAILS[key];
		setSavingKey(key, true);
		setError(null);
		setMessage(null);
		setFlags((current) => ({ ...current, [key]: next }));

		const res = await featureFlagsApi.setEnabled(key, next);
		setSavingKey(key, false);

		if (res.error) {
			setFlags((current) => ({ ...current, [key]: !next })); // roll back
			showError(
				res.message ?? t('Failed to update {name}. Please try again.', { name: t(name) }),
			);
			return;
		}
		if (key === SEMANTIC_COMPILATION_KEY && res.enabled) {
			setCompilationStatusNonce((nonce) => nonce + 1);
		}
		showMessage(t(res.enabled ? '{name} enabled.' : '{name} disabled.', { name: t(name) }));
		// The nav and Discovery filters are server-rendered from these flags.
		router.refresh();
	};

	const renderFlagCard = (key: FeatureFlagKey) => {
		const { name, description } = FEATURE_FLAG_DETAILS[key];
		const blocked = NEEDS_CONVERSATION.includes(key) && !flags[CONVERSATION_KEY];
		return (
			<div
				key={key}
				className={`flex items-center justify-between rounded-lg border border-divider bg-surface-default px-4 py-3 ${blocked ? 'opacity-60' : ''}`}
			>
				<div className="flex flex-col pr-4">
					<span className="text-sm font-semibold text-heading">{t(name)}</span>
					<span className="text-xs text-secondary">{t(description)}</span>
					{blocked ? (
						<span className="text-xs text-secondary italic">
							{t(NEEDS_CONVERSATION_NOTE)}
						</span>
					) : null}
				</div>
				<Toggle
					checked={flags[key]}
					aria-label={t(name)}
					disabled={blocked || saving.has(key)}
					onChange={() => handleToggle(key)}
				/>
			</div>
		);
	};

	const renderFlagGroup = (group: { name: string; keys: FeatureFlagKey[] }) => (
		<section key={group.name}>
			<h2 className="mb-2 text-base font-semibold text-heading dark:text-zinc-100">
				{t(group.name)}
			</h2>
			<div className="flex flex-col gap-3">
				{group.keys.map((key) =>
					key === SLACK_KEY ? (
						<Fragment key={key}>
							{renderFlagCard(key)}
							<SlackPanel paused={!(flags[SLACK_KEY] && flags[CONVERSATION_KEY])} />
						</Fragment>
					) : (
						renderFlagCard(key)
					),
				)}
			</div>
		</section>
	);

	return (
		<div className="h-full overflow-auto p-6 pt-10">
			<div className="mx-auto max-w-4xl">
				<div className="mb-12 flex items-center gap-2">
					<h1 className="text-xl font-semibold text-heading dark:text-zinc-100">
						{t('Management')}
					</h1>
					<Tooltip
						slotContent={t(PAGE_HINT)}
						side="bottom"
						align="start"
						className="z-[1000] max-w-[min(360px,90vw)] rounded-lg border border-zinc-200 bg-white p-2 text-xs leading-5 text-body shadow-xl dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-300"
					>
						<button
							type="button"
							aria-label={t(PAGE_HINT)}
							className="flex cursor-pointer items-center text-secondary transition-colors hover:text-heading dark:hover:text-zinc-100"
						>
							<Icon name={IconName.Info} className="h-4 w-4" />
						</button>
					</Tooltip>
				</div>

				<div className="flex flex-col gap-12">
					{GROUPS_BEFORE_COMPILATION.map(renderFlagGroup)}

					<section>
						<h2 className="mb-1 text-base font-semibold text-heading dark:text-zinc-100">
							{t('Semantic Compilation')}
						</h2>
						<p className="mb-3 text-xs text-secondary">
							{t(
								'When enabled, the ingestion service compiles the semantic layer for every connected database on startup and once every 24 hours. Enabling it also triggers a compilation run immediately.',
							)}
						</p>
						<div className="mb-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-700">
							<div>
								<label
									htmlFor="semantic-content-language"
									className="block text-sm font-medium text-heading dark:text-zinc-100"
								>
									{t('Semantic Content Language')}
								</label>
								<p
									id="semantic-content-language-hint"
									className="text-xs text-secondary"
								>
									{t(
										'Language for new terms and descriptions from the next compilation.',
									)}
								</p>
							</div>
							<select
								id="semantic-content-language"
								aria-describedby="semantic-content-language-hint"
								value={language}
								disabled={savingLanguage}
								onChange={(event) =>
									updateLanguage(readSemanticContentLanguage(event.target.value))
								}
								className="rounded-md border border-zinc-300 bg-white px-3 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-900"
							>
								<option value="zh-CN" lang="zh-CN">
									简体中文
								</option>
								<option value="en" lang="en">
									English
								</option>
							</select>
						</div>
						<SemanticCompilationPanel
							enabled={flags[SEMANTIC_COMPILATION_KEY]}
							statusNonce={compilationStatusNonce}
							hasDatabases={hasDatabases}
							onMessage={showMessage}
							onError={showError}
						>
							<div className="flex items-center justify-between rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-700">
								<div className="flex flex-col pr-4">
									<span className="text-sm font-medium text-heading dark:text-zinc-100">
										{t('Enable Semantic Compilation')}
									</span>
									<span className="text-xs text-secondary">
										{flags[SEMANTIC_COMPILATION_KEY]
											? t('Running on the 24h schedule.')
											: t('Currently off.')}
									</span>
								</div>
								<Toggle
									checked={flags[SEMANTIC_COMPILATION_KEY]}
									aria-label={t('Enable Semantic Compilation')}
									disabled={saving.has(SEMANTIC_COMPILATION_KEY)}
									onChange={() => handleToggle(SEMANTIC_COMPILATION_KEY)}
								/>
							</div>
						</SemanticCompilationPanel>
						<SemanticLocalizationPanel onError={showError} />
					</section>

					{GROUPS_AFTER_COMPILATION.map(renderFlagGroup)}

					<section>
						<h2 className="mb-2 text-base font-semibold text-heading dark:text-zinc-100">
							{t('Agent')}
						</h2>
						<div className="flex flex-col gap-3">
							{AGENT_FLAGS.map(renderFlagCard)}
							<SqlQueryTimeoutCard
								initialSeconds={initialTimeoutSeconds}
								onError={showError}
								onSaved={(seconds) =>
									showMessage(
										t('SQL query timeout set to {seconds} seconds.', {
											seconds,
										}),
									)
								}
							/>
						</div>
					</section>
				</div>
			</div>

			<Toast
				open={error !== null}
				message={error ?? ''}
				variant={ToastVariant.Error}
				onClose={() => setError(null)}
			/>
			<Toast
				open={message !== null}
				message={message ?? ''}
				variant={ToastVariant.Success}
				onClose={() => setMessage(null)}
			/>
		</div>
	);
};
