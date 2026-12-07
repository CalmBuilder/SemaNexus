// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { ImportExportView } from './ImportExportView';

export default function ImportExportSettingsPage() {
	return (
		<main className="min-h-0 min-w-0 flex-1 overflow-y-auto bg-surface-system p-10">
			<div className="mx-auto w-full max-w-[900px]">
				<ImportExportView />
			</div>
		</main>
	);
}
