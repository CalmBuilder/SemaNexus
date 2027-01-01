// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : index.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import common from './common';
import commonExtra from './common-extra';
import auth from './auth';
import chat from './chat';
import analysis from './analysis';
import catalog from './catalog';
import settings from './settings';
import data from './data';
import exploration from './exploration';
import terms from './terms';
import chart from './chart';
import featureFlags from './feature-flags';
import catalogUpdate from './catalog-update';
import documents from './documents';
import syncUpdate from './sync-update';

export const chineseMessages: Record<string, string> = {
	...common,
	...commonExtra,
	...auth,
	...chat,
	...analysis,
	...catalog,
	...settings,
	...data,
	...exploration,
	...terms,
	...chart,
	...featureFlags,
	...catalogUpdate,
	...syncUpdate,
	...documents,
};
