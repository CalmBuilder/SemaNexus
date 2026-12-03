// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : utils.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { DataModels } from '@/enums/datasources';

export function getTitleFromDataModelType(type: DataModels): string {
	return String(type).toLowerCase().replace(/_/g, ' ');
}
