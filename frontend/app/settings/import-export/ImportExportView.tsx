// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : ImportExportView.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { useI18n } from '@/i18n';
import { translateSettingsError } from '@/i18n/settings-errors';

import { useEffect, useState } from 'react';
import { datasources } from '@/api/datasources';
import { modelInterchangeApi } from '@/api/modelInterchange';
import { Button } from '@/common/Button';
import { FileUpload } from '@/common/FileUpload';
import { Icon, IconName } from '@/common/icons';
import { ConfirmModal } from '@/common/modal';
import { ProgressBar } from '@/common/ProgressBar';
import { SkeletonRows } from '@/common/Skeleton';
import { Toast } from '@/common/Toast';
import { Toggle } from '@/common/Toggle';
import { ButtonTheme, Size } from '@/enums/button';
import { ModelFormat } from '@/enums/modelInterchange';
import { ToastVariant } from '@/enums/toast';
import { useSmoothProgress } from '@/lib/useSmoothProgress';
import type { Database } from '@/types/datasources';
import type {
	ImportEntityCounts,
	ImportIdentityConflict,
	ImportSummary,
} from '@/types/modelInterchange';

const FORMAT_LABEL: Record<ModelFormat, string> = {
	[ModelFormat.SEMANEXUS]: 'Native SemaNexus',
	[ModelFormat.OSSIE]: 'Apache Ossie',
};

const EXPORT_FILENAME: Record<ModelFormat, string> = {
	[ModelFormat.SEMANEXUS]: 'semanexus-model.yaml',
	[ModelFormat.OSSIE]: 'ossie-model.yaml',
};

// The Ossie semantic model, ontology and mapping, which are separate documents.
const OSSIE_WITH_ONTOLOGY_FILENAME = 'ossie-model.zip';

const FORMAT_OPTIONS: { value: ModelFormat; description: string }[] = [
	{
		value: ModelFormat.SEMANEXUS,
		description: 'Everything SemaNexus stores, including catalog objects Ossie cannot name.',
	},
	{
		value: ModelFormat.OSSIE,
		description: 'Open Semantic Interchange model, portable to other Ossie tools.',
	},
];

const downloadBlob = (blob: Blob, filename: string) => {
	const url = URL.createObjectURL(blob);
	const link = document.createElement('a');
	link.href = url;
	link.download = filename;
	document.body.appendChild(link);
	link.click();
	link.remove();
	URL.revokeObjectURL(url);
};

const createdCountEntries = (counts: ImportEntityCounts): [string, number][] =>
	Object.entries(counts).filter(([, value]) => value > 0);

const conflictValue = (value: unknown): string => {
	if (value == null || value === '') return '—';
	return typeof value === 'string' ? value : (JSON.stringify(value) ?? String(value));
};

const identityConflictMessages: Record<string, string> = {
	duplicate_payload_id: 'Duplicate ID in the file. Give different objects distinct IDs.',
	duplicate_payload_path:
		'Duplicate object path in the file. Remove duplicates or use distinct paths.',
	ambiguous_id:
		'An ID matches multiple existing objects. Ask a catalog administrator to resolve it.',
	identity_path_mismatch:
		'The ID belongs to a different parent. Compare the exported object path before editing IDs.',
	natural_name_conflict:
		'An existing object has the same path but a different ID. Export the catalog and compare them.',
	integrity_conflict:
		'The catalog changed during import or a uniqueness rule was violated. Review it and retry.',
};

const readIdentityConflicts = (detail: unknown): ImportIdentityConflict[] | null => {
	if (detail == null || typeof detail !== 'object') return null;
	const value = detail as { code?: unknown; conflicts?: unknown };
	if (value.code !== 'model_import_conflict' || !Array.isArray(value.conflicts)) return null;
	return value.conflicts.flatMap((item: unknown) => {
		if (item == null || typeof item !== 'object') return [];
		const conflict = item as Record<string, unknown>;
		if (typeof conflict.kind !== 'string') return [];
		return [
			{
				kind: conflict.kind,
				entityType:
					typeof conflict.entity_type === 'string' ? conflict.entity_type : undefined,
				proposedId:
					typeof conflict.proposed_id === 'string' ? conflict.proposed_id : undefined,
				path: Array.isArray(conflict.path)
					? conflict.path.filter((part): part is string => typeof part === 'string')
					: [],
				existingIds: Array.isArray(conflict.existing_ids)
					? conflict.existing_ids.filter((id): id is string => typeof id === 'string')
					: [],
			},
		];
	});
};

const checkboxClassName =
	'h-4 w-4 rounded border-zinc-300 text-brand dark:text-brand-light focus:ring-brand/30';

const radioClassName =
	'mt-0.5 h-4 w-4 border-zinc-300 text-brand dark:text-brand-light focus:ring-brand/30';

const isYamlFile = (file: File): boolean => /\.ya?ml$/i.test(file.name);

const validateYamlFile = (file: File): string | null =>
	isYamlFile(file) ? null : 'Please choose a .yaml or .yml file.';

export const ImportExportView = () => {
	const { t } = useI18n();
	const [databases, setDatabases] = useState<Database[]>([]);
	const [databasesLoading, setDatabasesLoading] = useState(true);
	const [databasesError, setDatabasesError] = useState<string | null>(null);
	const [selectedDbIds, setSelectedDbIds] = useState<Set<string>>(new Set());

	const [exportFormat, setExportFormat] = useState<ModelFormat>(ModelFormat.SEMANEXUS);
	const [includeOntology, setIncludeOntology] = useState(true);
	const [exporting, setExporting] = useState(false);
	const [exportError, setExportError] = useState<string | null>(null);
	const [exportMessage, setExportMessage] = useState<string | null>(null);
	const exportProgress = useSmoothProgress();

	const [importFile, setImportFile] = useState<File | null>(null);
	const [replace, setReplace] = useState(true);
	const [embed, setEmbed] = useState(true);
	const [confirmImportOpen, setConfirmImportOpen] = useState(false);
	const [importing, setImporting] = useState(false);
	const [importError, setImportError] = useState<string | null>(null);
	const [identityConflicts, setIdentityConflicts] = useState<ImportIdentityConflict[] | null>(
		null,
	);
	const [importSummary, setImportSummary] = useState<ImportSummary | null>(null);

	useEffect(() => {
		let active = true;
		void (async () => {
			setDatabasesLoading(true);
			const res = await datasources.getDBs();
			if (!active) return;
			if (res.error) {
				setDatabasesError(res.message ?? 'Failed to load databases.');
				setDatabases([]);
			} else {
				const data = res.data ?? [];
				setDatabasesError(null);
				setDatabases(data);
				// Default to exporting everything.
				setSelectedDbIds(new Set(data.map((db) => db.id)));
			}
			setDatabasesLoading(false);
		})();
		return () => {
			active = false;
		};
	}, []);

	const allSelected = databases.length > 0 && selectedDbIds.size === databases.length;

	const toggleDatabase = (id: string) => {
		setSelectedDbIds((prev) => {
			const next = new Set(prev);
			if (next.has(id)) {
				next.delete(id);
			} else {
				next.add(id);
			}
			return next;
		});
	};

	const toggleSelectAll = () => {
		setSelectedDbIds(allSelected ? new Set() : new Set(databases.map((db) => db.id)));
	};

	const handleExport = async () => {
		if (selectedDbIds.size === 0 || exporting) return;
		const withOntology = exportFormat === ModelFormat.OSSIE && includeOntology;
		setExporting(true);
		setExportError(null);
		// The YAML arrives in one response, so this eases toward 90% while we
		// wait, then `complete()` snaps to 100% when the file is ready.
		exportProgress.start({
			tauMs:
				2200 + selectedDbIds.size * 450 + (exportFormat === ModelFormat.OSSIE ? 1200 : 0),
		});
		try {
			const res = await modelInterchangeApi.exportModel(
				Array.from(selectedDbIds),
				exportFormat,
				withOntology,
			);
			if (res.error) {
				exportProgress.fail();
				setExportError(res.message ?? t('Failed to export model.'));
				return;
			}
			await exportProgress.complete();
			downloadBlob(
				res.blob,
				withOntology ? OSSIE_WITH_ONTOLOGY_FILENAME : EXPORT_FILENAME[exportFormat],
			);
			setExportMessage(
				withOntology
					? t('Model exported as {format}, with its ontology and mapping.', {
							format: t(FORMAT_LABEL[exportFormat]),
						})
					: t('Model exported as {format}.', { format: t(FORMAT_LABEL[exportFormat]) }),
			);
		} catch {
			exportProgress.fail();
			setExportError(t('Failed to export model.'));
		} finally {
			setExporting(false);
		}
	};

	const handleImportFileChange = (file: File | null) => {
		setImportFile(file);
		setImportError(null);
		setIdentityConflicts(null);
		setImportSummary(null);
	};

	const handleRequestImport = () => {
		if (!importFile || importing) return;
		setImportError(null);
		setIdentityConflicts(null);
		setConfirmImportOpen(true);
	};

	const handleCancelImport = () => {
		if (importing) return;
		setConfirmImportOpen(false);
	};

	const handleConfirmImport = async () => {
		if (!importFile) return;
		setImporting(true);
		setImportError(null);
		setIdentityConflicts(null);
		const res = await modelInterchangeApi.importModel(importFile, { replace, embed });
		setImporting(false);

		if (res.error) {
			const conflicts = readIdentityConflicts(res.detail);
			if (conflicts !== null) {
				setIdentityConflicts(conflicts);
				setImportError(
					t('The model contains identity conflicts; no changes were applied.'),
				);
			} else {
				setImportError(res.message ?? t('Failed to import model.'));
			}
			return;
		}

		setImportSummary(res.summary);
		setConfirmImportOpen(false);
		setImportFile(null);
	};

	return (
		<div className="mx-auto w-full max-w-2xl space-y-6">
			<h1 className="text-lg font-semibold text-heading dark:text-zinc-100">
				{t('Import / Export')}
			</h1>

			<section className="rounded-lg border border-zinc-200 p-5 dark:border-zinc-700">
				<h2 className="text-sm font-semibold text-heading dark:text-zinc-100">
					{t('Export Model')}
				</h2>
				<p className="mt-1 text-xs text-secondary">
					{t(
						'Download the catalog and semantic layer for the selected databases as a YAML file, or as a .zip when the Ossie ontology is included.',
					)}
				</p>

				<fieldset className="mt-4">
					<legend className="text-xs font-medium text-heading dark:text-zinc-200">
						{t('Format')}
					</legend>
					<div className="mt-2 grid gap-2 sm:grid-cols-2">
						{FORMAT_OPTIONS.map(({ value, description }) => (
							<label
								key={value}
								className="flex cursor-pointer items-start gap-2 rounded-lg border border-zinc-200 px-3 py-2 hover:bg-zinc-50 dark:border-zinc-700 dark:hover:bg-zinc-800/80"
							>
								<input
									type="radio"
									name="export-format"
									value={value}
									checked={exportFormat === value}
									onChange={() => setExportFormat(value)}
									className={radioClassName}
								/>
								<span>
									<span className="block text-sm font-medium text-heading dark:text-zinc-100">
										{t(FORMAT_LABEL[value])}
									</span>
									<span className="block text-xs text-secondary">
										{t(description)}
									</span>
								</span>
							</label>
						))}
					</div>
				</fieldset>

				{exportFormat === ModelFormat.OSSIE ? (
					<div className="mt-3 flex items-center justify-between rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-700">
						<div className="flex flex-col">
							<span className="text-sm font-medium text-heading dark:text-zinc-100">
								{t('Include Ontology and Mapping')}
							</span>
							<span className="text-xs text-secondary">
								{t(
									'Also exports the terms as an Ossie ontology, with a mapping onto the semantic model, as a .zip of three files.',
								)}
							</span>
						</div>
						<Toggle
							checked={includeOntology}
							aria-label={t('Include Ontology and Mapping')}
							onChange={setIncludeOntology}
						/>
					</div>
				) : null}

				{databasesLoading ? (
					<div className="mt-4">
						<SkeletonRows rows={3} />
					</div>
				) : databasesError ? (
					<p className="mt-4 text-sm text-red-600 dark:text-red-400">
						{translateSettingsError(databasesError, t)}
					</p>
				) : databases.length === 0 ? (
					<p className="mt-4 text-sm text-secondary">{t('No Databases Found.')}</p>
				) : (
					<div className="mt-4 space-y-2">
						<label className="flex cursor-pointer items-center gap-3 rounded-md px-2 py-1.5 hover:bg-zinc-50 dark:hover:bg-zinc-800/80">
							<input
								type="checkbox"
								checked={allSelected}
								onChange={toggleSelectAll}
								className={checkboxClassName}
							/>
							<span className="text-sm font-medium text-heading dark:text-zinc-200">
								{allSelected ? t('Deselect all') : t('Select all')}
							</span>
						</label>
						<div className="max-h-56 overflow-y-auto rounded-md border border-zinc-100 dark:border-zinc-800">
							{databases.map((db) => (
								<label
									key={db.id}
									className="flex cursor-pointer items-center gap-3 border-b border-zinc-100 px-3 py-2 last:border-b-0 hover:bg-zinc-50 dark:border-zinc-800 dark:hover:bg-zinc-800/80"
								>
									<input
										type="checkbox"
										checked={selectedDbIds.has(db.id)}
										onChange={() => toggleDatabase(db.id)}
										className={checkboxClassName}
									/>
									<span className="text-sm text-heading dark:text-zinc-200">
										{db.name}
									</span>
								</label>
							))}
						</div>
					</div>
				)}

				{exportError ? (
					<p className="mt-3 text-sm text-red-600 dark:text-red-400">
						{translateSettingsError(exportError, t)}
					</p>
				) : null}

				{exporting ? (
					<ProgressBar
						value={exportProgress.value}
						showValue
						label={t('Exporting')}
						className="mt-4"
						aria-label={t('Exporting model, {percent} percent', {
							percent: Math.round(exportProgress.value),
						})}
					/>
				) : null}

				<div className="mt-4 flex justify-end">
					<Button
						theme={ButtonTheme.Primary}
						size={Size.REGULAR}
						type="button"
						onClick={() => {
							void handleExport();
						}}
						disabled={selectedDbIds.size === 0 || exporting || databasesLoading}
						loading={exporting}
						iconPosition="left"
					>
						<Icon name={IconName.Download} className="h-4 w-4" />
						{exporting ? t('Exporting…') : t('Export')}
					</Button>
				</div>
			</section>

			<section className="rounded-lg border border-zinc-200 p-5 dark:border-zinc-700">
				<h2 className="text-sm font-semibold text-heading dark:text-zinc-100">
					{t('Import Model')}
				</h2>
				<p className="mt-1 text-xs text-secondary">
					{t(
						'Upload a native SemaNexus or Apache Ossie model YAML file to write it into the catalog and semantic layer. The format is detected from the file.',
					)}
				</p>

				<FileUpload
					value={importFile}
					onChange={handleImportFileChange}
					onError={setImportError}
					validate={(file) => {
						const error = validateYamlFile(file);
						return error ? t(error) : null;
					}}
					accept=".yaml,.yml"
					description={t('YAML files (.yaml, .yml)')}
					aria-label={t('Upload a SemaNexus or Apache Ossie model YAML file')}
					className="mt-4"
				/>

				{importError && !confirmImportOpen ? (
					<p className="mt-2 text-sm text-red-600 dark:text-red-400">
						{translateSettingsError(importError, t)}
					</p>
				) : null}

				<div className="mt-4 flex items-center justify-between rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-700">
					<div className="flex flex-col">
						<span className="text-sm font-medium text-heading dark:text-zinc-100">
							{t('Replace Existing Data')}
						</span>
						<span className="text-xs text-secondary">
							{t(
								"Deletes semantic-layer data for the imported databases that isn't in this file.",
							)}
						</span>
					</div>
					<Toggle
						checked={replace}
						aria-label={t('Replace Existing Data')}
						onChange={setReplace}
					/>
				</div>

				<div className="mt-3 flex items-center justify-between rounded-lg border border-zinc-200 px-4 py-3 dark:border-zinc-700">
					<div className="flex flex-col">
						<span className="text-sm font-medium text-heading dark:text-zinc-100">
							{t('Regenerate Embeddings')}
						</span>
						<span className="text-xs text-secondary">
							{t(
								'Embeds newly created nodes and pushes them into the vector databases.',
							)}
						</span>
					</div>
					<Toggle
						checked={embed}
						aria-label={t('Regenerate Embeddings')}
						onChange={setEmbed}
					/>
				</div>

				{importSummary ? (
					<div className="mt-3 rounded-lg border border-brand/30 bg-brand/5 dark:bg-brand-light/5 p-3 text-xs text-body dark:text-zinc-300">
						<p className="font-medium text-heading dark:text-zinc-100">
							{t('Import Summary')}
						</p>
						<ul className="mt-1.5 space-y-0.5">
							<li>
								{t('Read as')} {t(FORMAT_LABEL[importSummary.format])}
							</li>
							{createdCountEntries(importSummary.created).map(([key, value]) => (
								<li key={key}>
									{t('Created {count} {type}', {
										count: value,
										type: t(key.replace(/_/g, ' ')),
									})}
								</li>
							))}
							{importSummary.updated
								? createdCountEntries(importSummary.updated).map(([key, value]) => (
										<li key={`updated-${key}`}>
											{t('Updated {count} {type}', {
												count: value,
												type: t(key.replace(/_/g, ' ')),
											})}
										</li>
									))
								: null}
							{importSummary.embeddings ? (
								<li>
									{importSummary.embeddings.skipped
										? t('Embeddings skipped (embed API key not configured).')
										: t(
												'Embedded {data} data row(s) and {semantic} semantic row(s).',
												{
													data: importSummary.embeddings.data_rows,
													semantic:
														importSummary.embeddings.semantic_rows,
												},
											)}
								</li>
							) : null}
						</ul>
						{importSummary.conflicts?.length ? (
							<div
								className="mt-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-950 dark:border-amber-700 dark:bg-amber-950/30 dark:text-amber-100"
								role="status"
							>
								<p className="font-medium">
									{t(
										'{count} changes were not applied. Review the conflicts below.',
										{
											count: importSummary.conflicts.length,
										},
									)}
								</p>
								<ul className="mt-2 space-y-2">
									{importSummary.conflicts.map((conflict, index) => (
										<li
											key={`${conflict.entity}-${conflict.id}-${conflict.field}-${index}`}
											className="break-words"
										>
											<p className="font-medium">
												{conflict.entity === 'term'
													? t('Term')
													: conflict.entity === 'column_attribute'
														? t('Column Attribute')
														: conflict.entity}
												{' · '}
												{conflict.field === 'name'
													? t('Name')
													: conflict.field === 'description'
														? t('Description')
														: conflict.field}
												{' · '}
												{conflict.reason === 'certified'
													? t('Certified value is protected')
													: conflict.reason === 'name in use'
														? t('Name is already in use')
														: conflict.reason}
											</p>
											<p>
												{t('Reference')}: {conflict.id}
											</p>
											<p>
												{t('Existing value')}:{' '}
												{conflictValue(conflict.kept)}
											</p>
											<p>
												{t('Imported value')}:{' '}
												{conflictValue(conflict.document)}
											</p>
										</li>
									))}
								</ul>
							</div>
						) : null}
					</div>
				) : null}

				<div className="mt-4 flex justify-end">
					<Button
						theme={ButtonTheme.Primary}
						size={Size.REGULAR}
						type="button"
						onClick={handleRequestImport}
						disabled={!importFile || importing}
						iconPosition="left"
					>
						<Icon name={IconName.Upload} className="h-4 w-4" />
						{t('Import')}
					</Button>
				</div>
			</section>

			<ConfirmModal
				open={confirmImportOpen}
				title={t('Import Model')}
				message={
					<>
						{t('This writes')} <strong>{importFile?.name}</strong>{' '}
						{t('into the catalog and semantic layer.')}
						{replace ? (
							<>
								{t('Because')} <strong>{t('Replace Existing Data')} </strong>{' '}
								{t(
									"is on, semantic-layer data for the imported databases that isn't in this file will be deleted. This action cannot be undone.",
								)}
							</>
						) : null}
						{identityConflicts?.length ? (
							<div className="mt-3 max-h-64 overflow-y-auto rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950 dark:border-amber-700 dark:bg-amber-950/30 dark:text-amber-100">
								<p className="font-medium">
									{t('Review the following import conflicts:')}
								</p>
								<ul className="mt-2 space-y-3">
									{identityConflicts.map((conflict, index) => (
										<li
											key={`${conflict.kind}-${conflict.proposedId ?? ''}-${index}`}
										>
											<p>
												{t(
													identityConflictMessages[conflict.kind] ??
														'Review the conflict before retrying.',
												)}
											</p>
											{conflict.entityType ? (
												<p>
													{t('Object type')}: {conflict.entityType}
												</p>
											) : null}
											{conflict.path.length ? (
												<p>
													{t('Object path')}: {conflict.path.join(' / ')}
												</p>
											) : null}
											{conflict.proposedId ? (
												<p>
													{t('Incoming ID')}: {conflict.proposedId}
												</p>
											) : null}
											{conflict.existingIds.length ? (
												<p>
													{t('Existing IDs')}:{' '}
													{conflict.existingIds.join(', ')}
												</p>
											) : null}
										</li>
									))}
								</ul>
							</div>
						) : null}
					</>
				}
				confirmLabel={t('Import')}
				tone="danger"
				onConfirm={handleConfirmImport}
				onCancel={handleCancelImport}
				confirming={importing}
				error={importError ? translateSettingsError(importError, t) : null}
			/>

			<Toast
				open={exportMessage !== null}
				message={exportMessage ?? ''}
				variant={ToastVariant.Success}
				onClose={() => setExportMessage(null)}
			/>
		</div>
	);
};
