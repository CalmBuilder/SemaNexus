// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : modelInterchange.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { ModelFormat } from '@/enums/modelInterchange';

/** Per-entity counts returned by POST /api/model/import (see semanexus/dal/model_interchange.py). */
export type ImportEntityCounts = {
	databases: number;
	schemas: number;
	tables: number;
	columns: number;
	terms: number;
	column_attributes: number;
	sql_attributes: number;
	custom_analyses: number;
};

export type ImportEmbedCounts = {
	data_rows: number;
	semantic_rows: number;
};

export type ImportEmbedResult = ImportEmbedCounts & {
	skipped: boolean;
	reason?: string;
};

export type ImportConflict = {
	entity: string;
	id: string;
	yaml_id: string;
	field: string;
	kept: unknown;
	document: unknown;
	reason: string;
};

export type ImportIdentityConflict = {
	kind: string;
	entityType?: string;
	proposedId?: string;
	path: string[];
	existingIds: string[];
};

export type ImportSummary = {
	format: ModelFormat;
	database_ids: string[];
	created: ImportEntityCounts;
	skipped: ImportEntityCounts;
	updated?: ImportEntityCounts;
	conflicts?: ImportConflict[];
	replace: boolean;
	terms: number;
	column_attributes: number;
	semantic_fks: number;
	sql_attributes: number;
	custom_analyses: number;
	pending_embed?: ImportEmbedCounts;
	embeddings?: ImportEmbedResult;
};

export type ImportModelResult = {
	success: boolean;
	summary: ImportSummary;
};
