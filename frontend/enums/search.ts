// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : search.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

/** Graph labels used as search types. `View` is Table + a view table_type. */
export enum SearchObjectType {
	Term = 'Term',
	Attribute = 'ColumnAttribute',
	SqlAttribute = 'SqlAttribute',
	Analysis = 'CustomAnalysis',
	PqlAnalysis = 'PqlAnalysis',
	Db = 'Database',
	Schema = 'Schema',
	Table = 'Table',
	View = 'View',
	Column = 'Column',
	/**
	 * A tag itself, not the objects carrying it — `LABEL_TAG` in
	 * `semanexus/dal/search.py`. Matched on its own name, and the only kind
	 * with no description.
	 */
	Tag = 'Tag',
}

export enum TextMatchOption {
	Contains = 'contains',
}
