// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : catalog-ids.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

export function splitId(id: string, expectedParts: number): string[] {
	const parts = id.split('|');
	if (parts.length !== expectedParts) {
		throw new Error(`Invalid ID: ${id}. Expected ${expectedParts} part(s) separated by '|'.`);
	}
	return parts;
}
