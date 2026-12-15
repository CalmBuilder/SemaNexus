// SPDX-License-Identifier: Apache-2.0

import { ExplorationLayer } from '../../../enums/exploration';
import { TableType } from '../../../enums/datasources';
import type { ExpansionEntity, ExplorationNode } from '@/types/exploration';

/** Determine visibility without mutating graph nodes or collapsing expansions. */
export const filterNodeIds = ({
	nodes,
	expanded,
	layer,
	schemaIds,
	tagIds,
	types = [],
	matchingTermIds,
}: {
	nodes: ExplorationNode[];
	expanded: ReadonlyMap<string, ExpansionEntity>;
	layer: ExplorationLayer;
	schemaIds: string[];
	tagIds: string[];
	types?: string[];
	matchingTermIds: ReadonlySet<string> | null;
}): Set<string> => {
	const hidden = new Set<string>();
	const baseNodeIds = new Set(nodes.map((node) => node.id));
	const hasTags = (tags: string[] | undefined) => tagIds.every((id) => tags?.includes(id));
	nodes.forEach((node) => {
		if (types.length > 0 && !types.includes(node.nodeType)) hidden.add(node.id);
		if (
			node.layer === ExplorationLayer.Data &&
			((schemaIds.length > 0 && !schemaIds.includes(node.schemaId)) ||
				(tagIds.length > 0 && !hasTags(node.tagIds)))
		)
			hidden.add(node.id);
		if (
			node.layer === ExplorationLayer.Semantic &&
			matchingTermIds &&
			!matchingTermIds.has(node.id)
		)
			hidden.add(node.id);
	});
	expanded.forEach((entity, id) => {
		// An expansion can mention a base node with less metadata than the graph.
		if (baseNodeIds.has(id)) return;
		// Unknown table types stay visible: treating an unknown view as a table
		// would make the filter silently hide the wrong objects.
		const type = entity.kind === 'table' ? entity.tableType : entity.kind;
		if (
			types.length > 0 &&
			type != null &&
			(layer === ExplorationLayer.Data
				? Object.values(TableType).includes(type as TableType)
				: type === 'term' || type === 'customAnalysis') &&
			!types.includes(type)
		)
			hidden.add(id);
		// A referencing column's schema is not necessarily the attribute's owner.
		const schemaId =
			entity.kind === 'columnAttribute' ? entity.filterSchemaId : entity.schemaId;
		if (
			layer === ExplorationLayer.Data &&
			schemaIds.length > 0 &&
			['schema', 'table', 'column', 'columnAttribute'].includes(entity.kind) &&
			schemaId &&
			!schemaIds.includes(schemaId)
		)
			hidden.add(id);
		if (
			layer === ExplorationLayer.Data &&
			entity.kind === 'table' &&
			tagIds.length > 0 &&
			entity.tagIds != null &&
			!hasTags(entity.tagIds)
		)
			hidden.add(id);
		if (
			layer === ExplorationLayer.Semantic &&
			entity.kind === 'term' &&
			matchingTermIds &&
			!matchingTermIds.has(id)
		)
			hidden.add(id);
	});
	return hidden;
};
