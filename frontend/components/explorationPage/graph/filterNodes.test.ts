// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest';
import { TableType } from '../../../enums/datasources';
import { ExplorationLayer } from '../../../enums/exploration';
import type {
	ExpansionEntity,
	ExplorationDataNode,
	ExplorationTermNode,
} from '../../../types/exploration';
import { filterNodeIds } from './filterNodes';

const table = (id: string, schemaId: string, tagIds: string[]): ExplorationDataNode => ({
	id,
	name: id,
	description: null,
	layer: ExplorationLayer.Data,
	nodeType: TableType.BASE_TABLE,
	relationshipCount: 0,
	databaseId: 'db',
	databaseName: 'db',
	schemaId,
	schemaName: schemaId,
	columnsCount: 0,
	sqlCount: 0,
	termsCount: 0,
	zones: [],
	tagIds,
});
const term = (id: string): ExplorationTermNode => ({
	id,
	name: id,
	description: null,
	synonyms: [],
	zones: [],
	layer: ExplorationLayer.Semantic,
	nodeType: 'term',
	relationshipCount: 0,
	columnAttributesCount: 0,
	sqlAttributesCount: 0,
});
const expansion = (
	id: string,
	kind: ExpansionEntity['kind'],
	extra: Partial<ExpansionEntity> = {},
): ExpansionEntity => ({ id, kind, name: id, description: null, viewHref: '/', ...extra });

describe('exploration visibility', () => {
	it('filters tagged tables and schemas while preserving shared base-node metadata', () => {
		const nodes = [
			table('orders', 'one', ['public', 'reviewed']),
			table('customers', 'two', ['public']),
		];
		const expanded = new Map([
			['orders', expansion('orders', 'table')],
			['extra', expansion('extra', 'table', { schemaId: 'one', tagIds: ['public'] })],
			['column', expansion('column', 'column', { schemaId: 'two' })],
		]);
		const hidden = filterNodeIds({
			nodes,
			expanded,
			layer: ExplorationLayer.Data,
			schemaIds: ['one'],
			tagIds: ['public', 'reviewed'],
			matchingTermIds: null,
		});
		expect([...hidden].sort()).toEqual(['column', 'customers', 'extra']);
		expect(hidden.has('orders')).toBe(false);
	});

	it('uses only the owning schema of an attribute, not a referencing column', () => {
		const expanded = new Map([
			['unknown', expansion('unknown', 'columnAttribute', { schemaId: 'two' })],
			[
				'known',
				expansion('known', 'columnAttribute', { schemaId: 'one', filterSchemaId: 'two' }),
			],
		]);
		const hidden = filterNodeIds({
			nodes: [],
			expanded,
			layer: ExplorationLayer.Data,
			schemaIds: ['one'],
			tagIds: [],
			matchingTermIds: null,
		});
		expect([...hidden]).toEqual(['known']);
	});

	it('keeps unknown expanded table tags visible until they can be loaded', () => {
		const expanded = new Map([
			['unknown', expansion('unknown', 'table')],
			['match', expansion('match', 'table', { tagIds: ['public'] })],
			['other', expansion('other', 'table', { tagIds: [] })],
		]);
		const hidden = filterNodeIds({
			nodes: [],
			expanded,
			layer: ExplorationLayer.Data,
			schemaIds: [],
			tagIds: ['public'],
			matchingTermIds: null,
		});
		expect([...hidden]).toEqual(['other']);
	});

	it('filters both base and expanded terms using the current scoped server result', () => {
		const nodes = [term('visible'), term('hidden')];
		const expanded = new Map([
			['also-hidden', expansion('also-hidden', 'term')],
			['table', expansion('table', 'table')],
		]);
		const hidden = filterNodeIds({
			nodes,
			expanded,
			layer: ExplorationLayer.Semantic,
			schemaIds: [],
			tagIds: [],
			matchingTermIds: new Set(['visible']),
		});
		expect([...hidden].sort()).toEqual(['also-hidden', 'hidden']);
	});

	it('filters known object types while keeping expansion tables of unknown type visible', () => {
		const view = { ...table('view', 'one', []), nodeType: TableType.VIEW };
		const expanded = new Map([
			['known', expansion('known', 'table', { tableType: TableType.VIEW })],
			['unknown', expansion('unknown', 'table')],
		]);
		const hidden = filterNodeIds({
			nodes: [table('table', 'one', []), view],
			expanded,
			layer: ExplorationLayer.Data,
			schemaIds: [],
			tagIds: [],
			types: [TableType.BASE_TABLE],
			matchingTermIds: null,
		});
		expect([...hidden].sort()).toEqual(['known', 'view']);
	});
});
