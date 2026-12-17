// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : analysis.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

export type CustomAnalysis = {
	id: string;
	name: string;
	description: string;
	sql: string;
	/** A user id or a group id; the creator owns an analysis. Null reads as unassigned. */
	owner_id?: string | null;
	created?: string | null;
	modified?: string | null;
	created_by?: string | null;
	modified_by?: string | null;
};

export type PqlAnalysis = {
	id: string;
	name: string;
	description: string;
	pql: string;
	/** A user id or a group id; the creator owns an analysis. Null reads as unassigned. */
	owner_id?: string | null;
	created?: string | null;
	modified?: string | null;
	created_by?: string | null;
	modified_by?: string | null;
};

/** One analysis as the Analyses page shows it, SQL or PQL alike. */
export type AnalysisItem = {
	id: string;
	name: string;
	description: string;
	/** The SQL or the PQL. */
	code: string;
	createdBy: string | null;
	modified: string | null;
};
