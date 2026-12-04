// SPDX-License-Identifier: Apache-2.0

export type LocalizationTable = {
	id: string;
	name: string;
	database_name: string;
	schema_name: string;
};

export type LocalizationBatchSummary = {
	id: string;
	status: 'preview' | 'applied' | 'rolled_back';
	created: string;
};

export type LocalizationCandidate = {
	key: string;
	id: string;
	kind: 'Table' | 'Column' | 'Term' | 'ColumnAttribute' | 'SqlAttribute';
	label: string;
	field: 'name' | 'description';
	before: string | null;
	after: string | null;
	source: 'generated' | 'manual' | 'imported' | 'fallback' | 'unknown';
	certified: boolean;
	status:
		| 'ready'
		| 'review'
		| 'protected'
		| 'fallback'
		| 'already_chinese'
		| 'cross_database'
		| 'multiple_columns'
		| 'name_conflict'
		| 'missing_translation'
		| 'missing_sql';
	tables: string[];
	sql_tables: string[];
	affects_index: boolean;
};

export type LocalizationBatch = LocalizationBatchSummary & {
	table_id: string;
	candidates: LocalizationCandidate[];
	selected: string[];
	vectors: number;
};
