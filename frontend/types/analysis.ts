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
};

export type PqlAnalysis = {
	id: string;
	name: string;
	description: string;
	pql: string;
};
