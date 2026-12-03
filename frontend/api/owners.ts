// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : owners.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { requests } from './requests';
import type { ApiResponse } from './types';
import type { Owner } from '@/types/owners';

export const ownersApi = {
	/** Every user and every group, with the permissions of their role. */
	list: (): Promise<ApiResponse<Owner[]>> => requests.get('owners'),
};
