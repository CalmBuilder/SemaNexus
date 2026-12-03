// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { Suspense } from 'react';

import { ExplorationView } from '@/components/explorationPage';
import { ExplorationLoader } from '@/components/explorationPage/ExplorationLoader';

export default function ExplorationPage() {
	return (
		<Suspense fallback={<ExplorationLoader />}>
			<ExplorationView />
		</Suspense>
	);
}
