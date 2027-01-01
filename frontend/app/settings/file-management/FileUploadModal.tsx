// All rights reserved.
// SPDX-License-Identifier: Apache-2.0

'use client';

import { MAX_FILES } from './TranscriptGuide';
import { useI18n } from '@/i18n';
import { useEffect, useRef, useState, type ChangeEvent, type DragEvent } from 'react';
import { Button } from '@/common/Button';
import { Icon, IconName } from '@/common/icons';
import { Modal } from '@/common/modal';
import { Spinner } from '@/common/Spinner';
import { Text } from '@/common/Text';
import { ButtonTheme, Size } from '@/enums/button';
import { TextVariant } from '@/enums/text';
import {
	acceptedExtensions,
	formatsNote,
	isAccepted,
	pickerFilter,
	rejectedMessage,
} from './uploads';

const NOTICE_MS = 4000;
const DUPLICATE_MESSAGE = 'File already added';
const uploadFailedMessage = (failed: number, total: number): string =>
	failed < total
		? `${failed} of ${total} files could not be uploaded.`
		: `The ${total === 1 ? 'file' : 'files'} could not be uploaded.`;

type FileStatus = 'pending' | 'uploading' | 'success' | 'error';

type QueuedFile = {
	id: number;
	file: File;
	status: FileStatus;
	/** Why the last attempt failed, as the server put it. */
	message?: string;
	/** The file is already uploaded: only Replace sends it again. */
	conflict?: boolean;
};

/** How one upload went. A conflict is a refusal the file can be replaced past. */
export type UploadOutcome = { ok: true } | { ok: false; message: string; conflict: boolean };

export type FileUploadModalProps = {
	open: boolean;
	onClose: () => void;
	/** Sends one file, replacing the one already uploaded when asked to. */
	onUpload: (file: File, replace: boolean) => Promise<UploadOutcome>;
	/** Called when a round of uploads ends with every file through, with how many were sent. */
	onResult?: (result: { total: number; failed: number }) => void;
	/** Upper-case file types the backend cannot read as it is set up now. */
	unavailableTypes?: string[];
};

const StatusMark = ({ status }: { status: FileStatus }) => {
	const { t } = useI18n();
	if (status === 'uploading') return <Spinner aria-label={t('Uploading')} />;
	if (status === 'success') {
		return (
			<Icon name={IconName.StatusSuccess} className="h-6 w-6" aria-label={t('Uploaded')} />
		);
	}
	if (status === 'error') {
		return (
			<Icon name={IconName.StatusError} className="h-6 w-6" aria-label={t('Upload failed')} />
		);
	}
	return null;
};

export const FileUploadModal = ({
	open,
	onClose,
	onUpload,
	onResult,
	unavailableTypes = [],
}: FileUploadModalProps) => {
	const { t, locale } = useI18n();
	const [files, setFiles] = useState<QueuedFile[]>([]);
	/** Footer message for the last action that went wrong; it dismisses itself. */
	const [notice, setNotice] = useState<string | null>(null);
	const [uploading, setUploading] = useState(false);
	const nextId = useRef(0);
	const inputRef = useRef<HTMLInputElement>(null);

	// A failed file stays in the queue and goes again on the next Upload; one
	// refused as a conflict would only be refused again, so it waits for Replace.
	const isUploadable = (item: QueuedFile): boolean =>
		item.status === 'pending' || (item.status === 'error' && !item.conflict);
	const hasPending = files.some(isUploadable);

	// The footer counts the failed files; why each failed is told under its name.
	const failedCount = files.filter((item) => item.status === 'error').length;
	const footerMessage =
		notice ??
		(failedCount > 0
			? locale === 'zh-CN'
				? `${files.length} 个文件中有 ${failedCount} 个上传失败。`
				: uploadFailedMessage(failedCount, files.length)
			: null);

	const reset = () => {
		setFiles([]);
		setNotice(null);
		setUploading(false);
	};

	// The message clears itself; a newer one restarts the timer.
	useEffect(() => {
		if (notice == null) return;
		const timer = window.setTimeout(() => setNotice(null), NOTICE_MS);
		return () => window.clearTimeout(timer);
	}, [notice]);

	const handleClose = () => {
		if (uploading) return;
		reset();
		onClose();
	};

	const addFiles = (incoming: File[]) => {
		if (uploading) return;
		const seen = new Set(files.map((item) => item.file.name));
		const supported = incoming.filter((file) => isAccepted(file.name, unavailableTypes));
		const fresh = supported.filter((file) => {
			if (seen.has(file.name)) return false;
			seen.add(file.name);
			return true;
		});
		const room = Math.max(0, MAX_FILES - files.length);
		const accepted = fresh.slice(0, room);
		const problem =
			supported.length > fresh.length
				? t(DUPLICATE_MESSAGE)
				: rejectedMessage(
						incoming
							.filter((file) => !supported.includes(file))
							.map((file) => file.name),
						fresh.length - accepted.length,
						MAX_FILES,
						unavailableTypes,
					);
		setNotice(
			locale === 'zh-CN' && problem && supported.length === fresh.length
				? `有 ${incoming.length - accepted.length} 个文件无法添加，请检查文件格式和数量限制。`
				: problem,
		);
		setFiles((held) => [
			...held,
			...accepted.map((file) => ({
				id: nextId.current++,
				file,
				status: 'pending' as const,
			})),
		]);
	};

	const handleInputChange = (event: ChangeEvent<HTMLInputElement>) => {
		addFiles(Array.from(event.target.files ?? []));
		event.target.value = '';
	};

	const handleDrop = (event: DragEvent<HTMLDivElement>) => {
		event.preventDefault();
		addFiles(Array.from(event.dataTransfer.files));
	};

	const removeFile = (id: number) => {
		setNotice(null);
		setFiles((held) => held.filter((item) => item.id !== id));
	};

	const updateFile = (id: number, change: Partial<QueuedFile>) =>
		setFiles((held) => held.map((item) => (item.id === id ? { ...item, ...change } : item)));

	/** Sends one file and records how it went; true when it went through. */
	const send = async (item: QueuedFile, replace: boolean): Promise<boolean> => {
		updateFile(item.id, { status: 'uploading', message: undefined, conflict: false });
		let outcome: UploadOutcome;
		try {
			outcome = await onUpload(item.file, replace);
		} catch {
			outcome = { ok: false, message: 'The upload could not be sent.', conflict: false };
		}
		if (outcome.ok) {
			updateFile(item.id, { status: 'success' });
			return true;
		}
		updateFile(item.id, {
			status: 'error',
			message: outcome.message,
			conflict: outcome.conflict,
		});
		return false;
	};

	/** Closes the popup once nothing is left to send. */
	const finish = (total: number, remaining: QueuedFile[]) => {
		if (remaining.some((item) => item.status !== 'success')) return;
		onResult?.({ total, failed: 0 });
		reset();
		onClose();
	};

	const handleUpload = async () => {
		const queue = files.filter(isUploadable);
		if (queue.length === 0) return;
		setUploading(true);
		setNotice(null);
		const results = await Promise.all(queue.map((item) => send(item, false)));
		setUploading(false);
		const failed = results.filter((ok) => !ok).length;
		if (failed > 0) {
			// Keep the popup open so the files that failed can be seen and retried;
			// the problem is told here only, never repeated as a toast.
			return;
		}
		// Everything went through: the files are listed behind, so the popup is
		// done — unless an earlier conflict is still waiting on Replace.
		const sent = new Set(queue.map((item) => item.id));
		finish(
			queue.length,
			files.filter((item) => !sent.has(item.id)),
		);
	};

	const handleReplace = async (item: QueuedFile) => {
		setUploading(true);
		setNotice(null);
		const ok = await send(item, true);
		setUploading(false);
		if (!ok) return;
		finish(
			1,
			files.filter((held) => held.id !== item.id),
		);
	};

	return (
		<Modal
			open={open}
			onClose={handleClose}
			dismissible={false}
			className="w-[760px] max-w-full"
		>
			<div className="flex items-center justify-between border-b border-[var(--color-menu-divider)] px-4 py-3">
				<div className="flex items-center gap-2">
					<Icon name={IconName.File} className="h-6 w-6 shrink-0 text-body" aria-hidden />
					<Text as="h2" variant={TextVariant.Heading} text={t('File Upload')} />
				</div>
				<Button
					theme={ButtonTheme.Icon}
					size={Size.SMALL}
					iconOnly
					onClick={handleClose}
					aria-label={t('Close')}
				>
					<Icon name={IconName.CloseX} className="h-6 w-6" aria-hidden />
				</Button>
			</div>

			<p className="px-4 pt-3 text-sm text-secondary">
				{t(
					'Documents are shared with file managers and are not checked for personal information. Only recognized JSON transcripts become personal memories.',
				)}
			</p>
			<div
				onDragOver={(event) => event.preventDefault()}
				onDrop={handleDrop}
				className="border-b border-[var(--color-menu-divider)]"
			>
				{files.length === 0 ? (
					<div>
						<div className="flex min-h-[286px] flex-col items-center justify-center gap-2.5 border border-dashed border-link bg-surface-upload px-3 py-5 text-center transition-colors hover:border-link hover:[&_button]:text-link-hover">
							<div className="text-sm text-body">
								<Text
									as="p"
									variant={TextVariant.Strong}
									text={t('Drag your file here')}
								/>
								<Text as="p" variant={TextVariant.Body} text={t('or')} />
							</div>
							<Button
								theme={ButtonTheme.HyperlinkOutline}
								size={Size.REGULAR}
								iconPosition="left"
								onClick={() => inputRef.current?.click()}
							>
								<Icon name={IconName.Upload} className="h-6 w-6" />
								{t('Upload from your computer')}
							</Button>
							<Text
								as="p"
								variant={TextVariant.Note}
								text={
									locale === 'zh-CN'
										? `支持 ${acceptedExtensions(unavailableTypes).join('、').toUpperCase()}，每次最多 ${MAX_FILES} 个文件。${unavailableTypes.length ? `未配置解析服务，暂不支持 ${unavailableTypes.join('、')}。` : ''}`
										: formatsNote(unavailableTypes, MAX_FILES)
								}
							/>
						</div>
					</div>
				) : (
					<div className="flex h-[284px] flex-col bg-surface-system">
						<ul
							className="flex min-h-0 flex-1 flex-col gap-[9px] overflow-y-auto p-5 pt-3"
							aria-label={t('Files to upload')}
						>
							{files.map((item) => (
								<li
									key={item.id}
									className="flex shrink-0 flex-col gap-1 rounded-lg border border-[var(--color-menu-divider)] bg-surface-default px-2 py-1.5"
								>
									<div className="flex items-center gap-1">
										<Icon
											name={IconName.File}
											className="h-6 w-6 shrink-0 text-body"
											aria-hidden
										/>
										<Text
											variant={TextVariant.NoteStrong}
											fill
											text={item.file.name}
										/>
										<div className="flex items-center gap-0.5">
											{item.conflict && (
												<Button
													theme={ButtonTheme.HyperlinkOutline}
													size={Size.SMALL}
													disabled={uploading}
													onClick={() => {
														void handleReplace(item);
													}}
												>
													{t('Replace')}
												</Button>
											)}
											<StatusMark status={item.status} />
											<Button
												theme={ButtonTheme.Icon}
												size={Size.SMALL}
												iconOnly
												disabled={item.status === 'uploading'}
												onClick={() => removeFile(item.id)}
												aria-label={t('Remove {name}', {
													name: item.file.name,
												})}
											>
												<Icon
													name={IconName.Trash}
													className="h-6 w-6"
													aria-hidden
												/>
											</Button>
										</div>
									</div>
									{item.status === 'error' && item.message != null && (
										<p className="break-words pr-2 pl-7 text-xs text-error-text">
											{t(item.message)}
										</p>
									)}
								</li>
							))}
						</ul>
					</div>
				)}
				<input
					ref={inputRef}
					type="file"
					multiple
					accept={pickerFilter(unavailableTypes)}
					onChange={handleInputChange}
					className="hidden"
				/>
			</div>

			<div className="flex items-center justify-between gap-4 border-t border-divider px-4 py-3">
				{footerMessage != null ? (
					<div role="alert" className="flex min-w-0 items-center gap-1">
						<Icon
							name={IconName.StatusError}
							className="h-6 w-6 shrink-0"
							aria-hidden
						/>
						<Text variant={TextVariant.Body} text={footerMessage} />
					</div>
				) : (
					<span />
				)}
				<div className="flex shrink-0 items-center gap-2">
					<Button theme={ButtonTheme.Outline} size={Size.REGULAR} onClick={handleClose}>
						{t('Cancel')}
					</Button>
					<Button
						theme={ButtonTheme.Primary}
						size={Size.REGULAR}
						iconPosition="left"
						disabled={!hasPending}
						loading={uploading}
						onClick={() => {
							void handleUpload();
						}}
					>
						<Icon name={IconName.Upload} className="h-6 w-6" />
						{t('Upload')}
					</Button>
				</div>
			</div>
		</Modal>
	);
};
