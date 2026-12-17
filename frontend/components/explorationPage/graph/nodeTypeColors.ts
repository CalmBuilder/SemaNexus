// SPDX-License-Identifier: Apache-2.0

import { TableType } from '@/enums/datasources';

export type NodeType =
	| 'term'
	| 'table'
	| 'view'
	| 'materializedView'
	| 'schema'
	| 'column'
	| 'columnAttribute'
	| 'sqlAttribute'
	| 'sql'
	| 'customAnalysis';

// Each node type uses its object color (Figma: Objects/*) so the graph, legend and
// cards match the design system. Canvas drawing needs literal hex, so the values are
// mirrored here from the `--color-obj-*` tokens in `globals.css`.
const SQL_OBJECT_ICON_COLOR = '#da4430'; // obj-project
const TABLE_OBJECT_ICON_COLOR = '#f19f7a'; // obj-table
const TERM_OBJECT_ICON_COLOR = '#47bac5'; // obj-term
const COLUMN_ATTRIBUTE_OBJECT_ICON_COLOR = '#4c6bba'; // obj-visualization
const CUSTOM_ANALYSIS_OBJECT_ICON_COLOR = '#bb3bdc'; // obj-analysis
const SQL_ATTRIBUTE_OBJECT_ICON_COLOR = '#f3c65b'; // obj-metric
const COLUMN_OBJECT_ICON_COLOR = '#da308b'; // obj-column
const VIEW_OBJECT_ICON_COLOR = '#7ac297'; // obj-published-ds (System Tag "View")
const MATERIALIZED_VIEW_OBJECT_ICON_COLOR = '#2da9d7'; // Figma Exploration nodes: Materialized View
const SCHEMA_OBJECT_ICON_COLOR = '#7cd49f'; // obj-schema

/**
 * Each type's own accent color — used on the canvas as a node's border (see
 * `NODE_TYPE_BORDER_COLOR`'s own former doc comment in `GraphCanvas.tsx`)
 * and, via this same map, as the swatch color for its entry in
 * `ExplorationView.tsx`'s "Viewing: ..." legend — one source of truth so the
 * two never drift apart.
 */
export const NODE_TYPE_ACCENT_COLOR: Record<NodeType, string> = {
	term: TERM_OBJECT_ICON_COLOR,
	table: TABLE_OBJECT_ICON_COLOR,
	view: VIEW_OBJECT_ICON_COLOR,
	materializedView: MATERIALIZED_VIEW_OBJECT_ICON_COLOR,
	schema: SCHEMA_OBJECT_ICON_COLOR,
	column: COLUMN_OBJECT_ICON_COLOR,
	columnAttribute: COLUMN_ATTRIBUTE_OBJECT_ICON_COLOR,
	sqlAttribute: SQL_ATTRIBUTE_OBJECT_ICON_COLOR,
	sql: SQL_OBJECT_ICON_COLOR,
	customAnalysis: CUSTOM_ANALYSIS_OBJECT_ICON_COLOR,
};

/**
 * The same object colors in dark mode (the Dark values of Objects/*, mirrored from the
 * `--color-obj-*` tokens in `globals.css`).
 */
export const NODE_TYPE_ACCENT_COLOR_DARK: Record<NodeType, string> = {
	term: '#5ec4dc', // obj-term
	table: '#f4aa90', // obj-table
	view: '#70c1d7', // System Tag "View" (dark)
	materializedView: '#2da9d7', // Figma Exploration nodes: Materialized View
	schema: '#90dec4', // obj-schema
	column: '#e34ba0', // obj-column
	columnAttribute: '#5d8fb3', // obj-visualization
	sqlAttribute: '#f5ca63', // obj-metric
	sql: '#e55c4c', // obj-project
	customAnalysis: '#b160e8', // obj-analysis
};

/**
 * The text/icon colour of each type's "System Tag" (✓System Tags page): the darker
 * Object Visual (`--color-objv-*`) value in light mode.
 */
export const NODE_TYPE_TAG_TEXT_COLOR: Record<NodeType, string> = {
	term: '#58762d',
	table: '#b94714',
	view: '#377750',
	materializedView: '#2da9d7',
	schema: '#287b49',
	column: '#b62171',
	columnAttribute: '#4361ae',
	sqlAttribute: '#845e03',
	sql: '#b63321',
	customAnalysis: '#a123c1',
};

/** The same System Tag text/icon colours in dark mode (Tags - Dark). */
export const NODE_TYPE_TAG_TEXT_COLOR_DARK: Record<NodeType, string> = {
	term: '#5ec4dc',
	table: '#f4aa90',
	view: '#70c1d7',
	materializedView: '#2da9d7',
	schema: '#90dec4',
	column: '#ea77b7',
	columnAttribute: '#7ca5c2',
	sqlAttribute: '#f5ca63',
	sql: '#eb8074',
	customAnalysis: '#c284ed',
};

/** The Exploration kind of a Data-layer node. */
export const dataNodeKind = (tableType: TableType): NodeType =>
	tableType === TableType.VIEW
		? 'view'
		: tableType === TableType.MATERIALIZED_VIEW
			? 'materializedView'
			: 'table';

/** Data objects use rounded squares so their shapes also distinguish them. */
export const isSquareKind = (kind: NodeType): boolean =>
	kind === 'table' || kind === 'view' || kind === 'materializedView';
