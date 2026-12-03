// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { redirect } from 'next/navigation';

export default function Home() {
	redirect('/chat');
}
